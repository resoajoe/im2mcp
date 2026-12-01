"""
Tests for client.py: tool discovery against a live MCP server, and the
CORS preflight route.

These catch SDK attribute renames (e.g. inputSchema -> input_schema) that the
pure MCP-protocol tests in test_mcp_integration.py do not exercise.
"""

import threading
import time

import httpx
import pytest
import uvicorn
from starlette.testclient import TestClient

import client
from server import mcp

HOST = "127.0.0.1"
PORT = 18766  # distinct from test_mcp_integration.py (18765) and the demo (8000)
MCP_URL = f"http://{HOST}:{PORT}/mcp/test"


@pytest.fixture(scope="module", autouse=True)
def live_server():
    app = mcp.streamable_http_app(streamable_http_path="/mcp/{path:path}", host=HOST)
    config = uvicorn.Config(app, host=HOST, port=PORT, log_level="error", loop="asyncio")
    threading.Thread(target=uvicorn.Server(config).run, daemon=True).start()
    for _ in range(30):
        try:
            httpx.get(f"http://{HOST}:{PORT}/", timeout=1)
            break
        except Exception:
            time.sleep(0.3)
    yield


async def test_discover_tools_returns_all_demo_tools():
    tools = await client._discover_tools(MCP_URL)
    assert {t["name"] for t in tools} == {"hello", "get_time", "roll_dice"}


async def test_discover_tools_reads_input_schema():
    tools = {t["name"]: t for t in await client._discover_tools(MCP_URL)}
    assert "name" in tools["hello"]["parameters"]["properties"]


def test_preflight_returns_204_with_cors_headers():
    c = TestClient(client.app, base_url="http://127.0.0.1:3000")
    for path in ("/api/connect", "/api/chat", "/api/disconnect"):
        r = c.options(path, headers={
            "Origin": "https://resoajoe.github.io",
            "Access-Control-Request-Method": "POST",
        })
        assert r.status_code == 204, path
        assert r.headers["access-control-allow-origin"] == "https://resoajoe.github.io"
        assert r.headers["access-control-allow-private-network"] == "true"


def test_preflight_does_not_allow_unknown_origin():
    c = TestClient(client.app, base_url="http://127.0.0.1:3000")
    r = c.options("/api/connect", headers={"Origin": "https://evil.example"})
    assert r.headers["access-control-allow-origin"] != "https://evil.example"


# ── Cross-site request protection ─────────────────────────────────────────

@pytest.mark.parametrize("path", ["/api/connect", "/api/chat", "/api/disconnect"])
def test_hostile_origin_is_rejected(path):
    c = TestClient(client.app, base_url="http://127.0.0.1:3000")
    r = c.post(path, content='{"address":"im:hello@localhost"}',
               headers={"Origin": "https://evil.example",
                        "Content-Type": "application/json"})
    assert r.status_code == 403


def test_simple_request_content_type_is_rejected():
    """text/plain skips the CORS preflight, so the server must refuse it."""
    c = TestClient(client.app, base_url="http://127.0.0.1:3000")
    before = len(client._sessions)
    r = c.post("/api/connect", content='{"address":"im:hello@localhost"}',
               headers={"Origin": "http://127.0.0.1:3000",
                        "Content-Type": "text/plain"})
    assert r.status_code == 415
    assert len(client._sessions) == before


def test_allowed_origin_with_json_passes_the_guard():
    c = TestClient(client.app, base_url="http://127.0.0.1:3000")
    r = c.post("/api/chat", json={"session_id": "nope", "message": "hi"},
               headers={"Origin": "https://resoajoe.github.io"})
    assert r.status_code == 404  # got past the guard, failed on unknown session
