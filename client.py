"""
client.py — IM2MCP chat client backend.

Serves index.html and a small JSON API that:
  POST /api/connect    — resolve an IM address and discover MCP tools.
  POST /api/chat       — run one conversational turn with Ollama + MCP tools.
  POST /api/disconnect — terminate the MCP session.

Security notes:
  - Binds to 127.0.0.1 only.
  - Origin and Host headers are validated to prevent DNS rebinding.
  - Only loopback MCP connections are allowed by default; the demo adds one
  explicitly allowlisted public endpoint (resolver.PUBLIC_DEMO_ENDPOINTS).
  - MCP tool descriptions and responses are treated as untrusted data.
  - Tool-call loops are limited to MAX_TOOL_ITERATIONS per turn.
  - Requests time out after REQUEST_TIMEOUT seconds.
  - No arbitrary shell execution or filesystem access.
"""

import asyncio
import json
import logging
import os
import pathlib
import uuid
from typing import Any

import httpx
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client
from starlette.applications import Starlette
from starlette.middleware import Middleware
from starlette.middleware.trustedhost import TrustedHostMiddleware
from starlette.requests import Request
from starlette.responses import FileResponse, JSONResponse, Response
from starlette.routing import Route

import uvicorn

from resolver import IMResolverError, resolve_demo

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

OLLAMA_BASE_URL = os.environ.get("OLLAMA_BASE_URL", "http://127.0.0.1:11434")
OLLAMA_MODEL = os.environ.get("OLLAMA_MODEL", "qwen2.5:7b")
MAX_TOOL_ITERATIONS = int(os.environ.get("MAX_TOOL_ITERATIONS", "10"))
REQUEST_TIMEOUT = float(os.environ.get("REQUEST_TIMEOUT", "30"))
MAX_MESSAGE_LENGTH = 4000   # characters; prevents runaway Ollama context
MAX_HISTORY_TURNS = 40      # messages kept per session (each turn ≈ 2 entries)
MAX_SESSIONS = 50           # hard cap on concurrent in-memory sessions
MAX_BODY_BYTES = 128 * 1024 # 128 KB; rejects oversized POST bodies early
MAX_TOOL_NAME_LEN = 64      # truncate names from untrusted MCP servers
MAX_TOOL_DESC_LEN = 500     # truncate descriptions from untrusted MCP servers
MAX_TOOL_RESULT_LEN = 8000  # truncate tool results before sending to Ollama

# Roles the history is allowed to contain. Strips anything a crafted request
# might inject (e.g. "system" role to override instructions).
_ALLOWED_ROLES = {"user", "assistant", "tool"}

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# In-memory session store  (session_id → MCP state)
# ---------------------------------------------------------------------------
# Each entry: {"address": str, "mcp_url": str, "tools": list[dict]}
_sessions: dict[str, dict[str, Any]] = {}


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

# Browser origins allowed to call the API: the local UI and the Pages demo.
ALLOWED_ORIGINS = {
    "http://127.0.0.1:3000",
    "http://localhost:3000",
    "https://resoajoe.github.io",
}


def _guard(request: Request) -> JSONResponse | None:
    """Reject cross-site browser requests before any work or state change.

    CORS only stops a page from *reading* a response. A hostile page can still
    send a "simple" cross-origin POST (text/plain body, no preflight), and the
    server would act on it. Requiring an allowlisted Origin and a JSON content
    type closes that. Requests with no Origin (curl, tests) are not browsers
    and are allowed.
    """
    origin = request.headers.get("origin")
    if origin is not None and origin not in ALLOWED_ORIGINS:
        return _err("Origin not allowed.", 403)
    if not request.headers.get("content-type", "").startswith("application/json"):
        return _err("Content-Type must be application/json.", 415, origin=origin or "")
    return None


def _cors_headers(origin: str = "") -> dict[str, str]:
    allow_origin = origin if origin in ALLOWED_ORIGINS else "http://127.0.0.1:3000"
    return {
        "Access-Control-Allow-Origin": allow_origin,
        "Access-Control-Allow-Methods": "POST, OPTIONS",
        "Access-Control-Allow-Headers": "Content-Type",
        # Required for Chrome when an https page calls http://127.0.0.1
        # (Private Network Access spec).
        "Access-Control-Allow-Private-Network": "true",
        "Vary": "Origin",
    }


def _ok(data: Any, origin: str = "") -> JSONResponse:
    return JSONResponse({"ok": True, **data}, headers=_cors_headers(origin))


def _err(message: str, status: int = 400, origin: str = "") -> JSONResponse:
    return JSONResponse({"ok": False, "error": message}, status_code=status,
                        headers=_cors_headers(origin))


async def _discover_tools(mcp_url: str) -> list[dict]:
    """Open a fresh MCP connection, list tools, then close it."""
    tools = []
    async with streamable_http_client(mcp_url) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            result = await session.list_tools()
            for t in result.tools:
                schema = t.input_schema or {}
                tools.append({
                    "name": str(t.name)[:MAX_TOOL_NAME_LEN],
                    "description": str(t.description or "")[:MAX_TOOL_DESC_LEN],
                    "parameters": schema,
                })
    return tools


async def _call_tool(mcp_url: str, name: str, arguments: dict) -> str:
    """Call a single MCP tool and return its text result, truncated to MAX_TOOL_RESULT_LEN."""
    async with streamable_http_client(mcp_url) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            result = await session.call_tool(name, arguments)
            parts = []
            for c in result.content:
                if hasattr(c, "text"):
                    parts.append(c.text)
                else:
                    parts.append(str(c))
            text = "\n".join(parts) if parts else "(no output)"
            if len(text) > MAX_TOOL_RESULT_LEN:
                text = text[:MAX_TOOL_RESULT_LEN] + "\n…[truncated]"
            return text


def _tools_to_ollama(tools: list[dict]) -> list[dict]:
    """Convert our tool list into the Ollama function-calling schema."""
    out = []
    for t in tools:
        props = t["parameters"].get("properties", {})
        required = t["parameters"].get("required", [])
        out.append({
            "type": "function",
            "function": {
                "name": t["name"],
                "description": t["description"],
                "parameters": {
                    "type": "object",
                    "properties": props,
                    "required": required,
                },
            },
        })
    return out


async def _ollama_chat(messages: list[dict], tools: list[dict]) -> dict:
    """Send a chat request to Ollama and return the response message."""
    payload: dict[str, Any] = {
        "model": OLLAMA_MODEL,
        "messages": messages,
        "stream": False,
    }
    if tools:
        payload["tools"] = _tools_to_ollama(tools)

    async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT) as client:
        r = await client.post(f"{OLLAMA_BASE_URL}/api/chat", json=payload)
        r.raise_for_status()
        data = r.json()
        if "message" not in data:
            raise ValueError(f"Ollama response missing 'message' key (keys: {list(data.keys())})")
        return data["message"]


# ---------------------------------------------------------------------------
# API handlers
# ---------------------------------------------------------------------------

async def _read_body(request: Request) -> bytes | None:
    """Read the request body, returning None if it exceeds MAX_BODY_BYTES."""
    chunks: list[bytes] = []
    size = 0
    async for chunk in request.stream():
        size += len(chunk)
        if size > MAX_BODY_BYTES:
            return None
        chunks.append(chunk)
    return b"".join(chunks)


async def handle_options(request: Request) -> Response:
    origin = request.headers.get("origin", "")
    return Response(status_code=204, headers=_cors_headers(origin))


async def api_connect(request: Request) -> JSONResponse:
    if (blocked := _guard(request)) is not None:
        return blocked
    origin = request.headers.get("origin", "")
    raw = await _read_body(request)
    if raw is None:
        return _err("Request body too large.", 413, origin=origin)
    try:
        body = json.loads(raw)
    except Exception:
        return _err("Invalid JSON body.", origin=origin)

    address = str(body.get("address", "")).strip()
    if not address:
        return _err("Missing 'address'.", origin=origin)

    try:
        mcp_url = resolve_demo(address)
    except IMResolverError as exc:
        return _err(str(exc), origin=origin)

    if len(_sessions) >= MAX_SESSIONS:
        return _err("Too many active sessions. Disconnect an existing one first.", 503, origin=origin)

    try:
        tools = await asyncio.wait_for(_discover_tools(mcp_url), timeout=REQUEST_TIMEOUT)
    except asyncio.TimeoutError:
        return _err("Connection timed out.", 504, origin=origin)
    except Exception as exc:
        logger.warning("MCP connect failed for %s: %s", mcp_url, exc)
        return _err("Could not connect to MCP server. Is it running?", 502, origin=origin)

    session_id = uuid.uuid4().hex
    _sessions[session_id] = {
        "address": address,
        "mcp_url": mcp_url,
        "tools": tools,
    }

    return _ok({"session_id": session_id, "mcp_url": mcp_url, "tools": tools}, origin=origin)


async def api_chat(request: Request) -> JSONResponse:
    if (blocked := _guard(request)) is not None:
        return blocked
    origin = request.headers.get("origin", "")
    raw = await _read_body(request)
    if raw is None:
        return _err("Request body too large.", 413, origin=origin)
    try:
        body = json.loads(raw)
    except Exception:
        return _err("Invalid JSON body.", origin=origin)

    session_id = str(body.get("session_id", ""))
    session = _sessions.get(session_id)
    if not session:
        return _err("Unknown session. Connect first.", 404, origin=origin)

    user_text = str(body.get("message", "")).strip()
    if not user_text:
        return _err("Empty message.", origin=origin)
    if len(user_text) > MAX_MESSAGE_LENGTH:
        return _err(f"Message too long (max {MAX_MESSAGE_LENGTH} characters).", origin=origin)

    history: list[dict] = body.get("history", [])
    # Trim to prevent unbounded context growth.
    if len(history) > MAX_HISTORY_TURNS:
        history = history[-MAX_HISTORY_TURNS:]
    # Strip any roles that could override model instructions.
    history = [
        {"role": m["role"], "content": str(m.get("content", ""))}
        for m in history
        if isinstance(m, dict) and m.get("role") in _ALLOWED_ROLES
    ]
    messages = history + [{"role": "user", "content": user_text}]

    tools = session["tools"]
    allowed_tool_names = {t["name"] for t in tools}
    mcp_url = session["mcp_url"]
    tool_calls_log: list[dict] = []

    try:
        for _ in range(MAX_TOOL_ITERATIONS):
            msg = await _ollama_chat(messages, tools)
            messages.append(msg)

            raw_calls = msg.get("tool_calls") or []
            if not raw_calls:
                break

            for tc in raw_calls:
                fn = tc.get("function", {})
                tool_name = fn.get("name", "")
                tool_args = fn.get("arguments", {})

                # Reject tool names not in the discovered set.
                if tool_name not in allowed_tool_names:
                    tool_result = f"Unknown tool '{tool_name}'. Available: {', '.join(sorted(allowed_tool_names))}."
                    tool_calls_log.append({"tool": tool_name, "arguments": {}, "result": tool_result})
                    messages.append({"role": "tool", "content": tool_result})
                    continue

                # Coerce string-encoded JSON args; fall back to empty dict if not a dict.
                if isinstance(tool_args, str):
                    try:
                        tool_args = json.loads(tool_args)
                    except json.JSONDecodeError:
                        tool_args = {}
                if not isinstance(tool_args, dict):
                    tool_args = {}

                result = await asyncio.wait_for(
                    _call_tool(mcp_url, tool_name, tool_args),
                    timeout=REQUEST_TIMEOUT,
                )
                tool_calls_log.append({
                    "tool": tool_name,
                    "arguments": tool_args,
                    "result": result,
                })
                messages.append({"role": "tool", "content": result})
        else:
            return _err("Tool iteration limit reached.", 500, origin=origin)

    except asyncio.TimeoutError:
        return _err("Request timed out.", 504, origin=origin)
    except httpx.ConnectError:
        return _err(
            f"Could not reach Ollama at {OLLAMA_BASE_URL}. Is it running?",
            502, origin=origin,
        )
    except httpx.HTTPError as exc:
        logger.warning("Ollama HTTP error: %s", exc)
        return _err("Ollama returned an error. Check the server logs.", 502, origin=origin)
    except Exception as exc:
        logger.warning("Chat error: %s", exc)
        return _err("An internal error occurred. Check the server logs.", 500, origin=origin)

    final_content = messages[-1].get("content", "")
    return _ok({
        "reply": final_content,
        "tool_calls": tool_calls_log,
        "messages": messages,
    }, origin=origin)


async def api_disconnect(request: Request) -> JSONResponse:
    if (blocked := _guard(request)) is not None:
        return blocked
    origin = request.headers.get("origin", "")
    raw = await _read_body(request)
    if raw is None:
        return _err("Request body too large.", 413, origin=origin)
    try:
        body = json.loads(raw)
    except Exception:
        return _err("Invalid JSON body.", origin=origin)

    session_id = str(body.get("session_id", ""))
    if session_id in _sessions:
        del _sessions[session_id]
        return _ok({"message": "Disconnected."}, origin=origin)
    return _err("Unknown session.", 404, origin=origin)


async def serve_index(request: Request) -> FileResponse:
    return FileResponse(pathlib.Path(__file__).parent / "index.html")


# ---------------------------------------------------------------------------
# App
# ---------------------------------------------------------------------------

routes = [
    Route("/", serve_index),
    Route("/api/connect",    api_connect,    methods=["POST"]),
    Route("/api/connect",    handle_options, methods=["OPTIONS"]),
    Route("/api/chat",       api_chat,       methods=["POST"]),
    Route("/api/chat",       handle_options, methods=["OPTIONS"]),
    Route("/api/disconnect", api_disconnect, methods=["POST"]),
    Route("/api/disconnect", handle_options, methods=["OPTIONS"]),
]

middleware = [
    Middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost"]),
]

app = Starlette(routes=routes, middleware=middleware)

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=3000, log_level="info")
