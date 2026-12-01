"""
Integration tests for the MCP server tools.

These tests start the server in-process, connect via the MCP client,
and verify that each tool returns the expected shape of response.

The server binds to 127.0.0.1:18765 during tests (port chosen to avoid
colliding with the production port 8000).
"""

import asyncio
import pathlib
import sys
import threading
import time

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))

TEST_PORT = 18765
TEST_HOST = "127.0.0.1"
MCP_URL = f"http://{TEST_HOST}:{TEST_PORT}/mcp/test"


# ── Server fixture ────────────────────────────────────────────────────────

def _run_server():
    """Start the MCP server in a background thread."""
    import uvicorn
    from server import mcp

    app = mcp.streamable_http_app(
        streamable_http_path="/mcp/{path:path}",
        host=TEST_HOST,
    )
    config = uvicorn.Config(app, host=TEST_HOST, port=TEST_PORT,
                            log_level="error", loop="asyncio")
    server = uvicorn.Server(config)
    server.run()


@pytest.fixture(scope="module", autouse=True)
def mcp_server():
    """Start the MCP server once for the whole module."""
    t = threading.Thread(target=_run_server, daemon=True)
    t.start()
    # Wait for the server to be ready.
    import httpx
    for _ in range(30):
        try:
            httpx.get(f"http://{TEST_HOST}:{TEST_PORT}/", timeout=1)
            break
        except Exception:
            time.sleep(0.3)
    yield


# ── Tests ─────────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_list_tools():
    from mcp import ClientSession
    from mcp.client.streamable_http import streamable_http_client

    async with streamable_http_client(MCP_URL) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            result = await session.list_tools()
            names = {t.name for t in result.tools}
            assert "hello" in names
            assert "get_time" in names
            assert "roll_dice" in names


@pytest.mark.asyncio
async def test_hello_default():
    from mcp import ClientSession
    from mcp.client.streamable_http import streamable_http_client

    async with streamable_http_client(MCP_URL) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            result = await session.call_tool("hello", {})
            text = result.content[0].text
            assert "Hello" in text


@pytest.mark.asyncio
async def test_hello_with_name():
    from mcp import ClientSession
    from mcp.client.streamable_http import streamable_http_client

    async with streamable_http_client(MCP_URL) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            result = await session.call_tool("hello", {"name": "Tester"})
            text = result.content[0].text
            assert "Tester" in text


@pytest.mark.asyncio
async def test_get_time():
    from mcp import ClientSession
    from mcp.client.streamable_http import streamable_http_client

    async with streamable_http_client(MCP_URL) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            result = await session.call_tool("get_time", {})
            text = result.content[0].text
            assert "UTC" in text


@pytest.mark.asyncio
async def test_roll_dice():
    from mcp import ClientSession
    from mcp.client.streamable_http import streamable_http_client

    async with streamable_http_client(MCP_URL) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            # Roll many times to cover the full 1-6 range and verify no wrong emoji.
            seen_numbers = set()
            for _ in range(30):
                result = await session.call_tool("roll_dice", {})
                text = result.content[0].text
                for n in range(1, 7):
                    if str(n) in text:
                        seen_numbers.add(n)
                # Die face 5 must show ⚄ (U+2684), not ⚅ (U+2685).
                if "5" in text:
                    assert "⚄" in text, f"Wrong face for 5 in: {text!r}"
            # After 30 rolls we should have seen most values.
            assert len(seen_numbers) >= 4


@pytest.mark.asyncio
async def test_tools_have_descriptions():
    from mcp import ClientSession
    from mcp.client.streamable_http import streamable_http_client

    async with streamable_http_client(MCP_URL) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            result = await session.list_tools()
            for t in result.tools:
                assert t.description, f"Tool '{t.name}' has no description"
