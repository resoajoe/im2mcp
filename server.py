"""
server.py — Example MCP server for IM2MCP.

Exposes three harmless tools:
  hello     — returns a friendly greeting.
  get_time  — returns the current UTC time.
  roll_dice — rolls a virtual six-sided die.

Run:
    python server.py

The server binds to 127.0.0.1:8000 and is reachable via:
    im:hello@localhost  →  http://localhost:8000/mcp/hello

Any MCP-compatible client can connect; the IM2MCP chat client is not
required.
"""

import random
from datetime import datetime, timezone

import uvicorn
from mcp.server.mcpserver import MCPServer

mcp = MCPServer(name="im2mcp-demo", description="IM2MCP demo server")


@mcp.tool(description="Returns a friendly greeting.")
def hello(name: str = "world") -> str:
    return f"Hello, {name}! 👋"


@mcp.tool(description="Returns the current UTC time.")
def get_time() -> str:
    now = datetime.now(timezone.utc)
    # Use now.day (int) instead of %-d, which is Linux-only.
    return f"It's {now.strftime('%H:%M:%S UTC on %A, %B')} {now.day}, {now.year}."


@mcp.tool(description="Rolls a six-sided die and returns the result.")
def roll_dice() -> str:
    result = random.randint(1, 6)
    faces = {1: "⚀", 2: "⚁", 3: "⚂", 4: "⚃", 5: "⚄", 6: "⚅"}
    return f"You rolled a {result}! {faces[result]}"


if __name__ == "__main__":
    # streamable_http_app mounts the MCP endpoint at /mcp/<path>.
    # The host parameter locks DNS rebinding protection to 127.0.0.1.
    app = mcp.streamable_http_app(
        streamable_http_path="/mcp/{path:path}",
        host="127.0.0.1",
    )
    uvicorn.run(app, host="127.0.0.1", port=8000, log_level="info")
