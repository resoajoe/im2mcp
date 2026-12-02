# Design — im2mcp-core

> Newly authored for Kiroween 2026. Derived from the existing implementation.

## Architecture

Three small components plus a static browser SDK and a demo site.

```
browser (index.html / im2mcp.js widget)
        │  HTTP JSON (POST /api/connect | /api/chat | /api/disconnect)
        ▼
client.py  (Starlette, 127.0.0.1:3000)
        │  MCP Streamable HTTP
        ▼
server.py  (official MCP SDK, 127.0.0.1:8000, path /mcp/{path})
        │
        ▼
Ollama (local model, tool calling)
```

## Components

- `resolver.py` — one regex plus an explicit host allowlist. No network.
- `server.py` — `MCPServer` from the official SDK; the three demo tools.
- `client.py` — resolves the address, discovers tools, runs the Ollama loop,
  caps iterations and time, stores sessions in memory.
- `index.html` / `im2mcp.js` — vanilla UI and an embeddable Shadow-DOM widget.
- `docs/index.html` — self-contained demo page for GitHub Pages.

## Security design

- Loopback-only binding for the local demo server.
- One explicit, allowlisted public MCP endpoint (`compare.ac`) so the
  convention can be demonstrated against a real server. All other public
  hosts are rejected; the local-part is a label, not a discovered path.
- Origin allowlist and required JSON content type before any state change.
- DNS-rebinding protection via `TrustedHostMiddleware`.
- Tool names, descriptions and results treated as untrusted and truncated.
- Timeouts and iteration caps on every model/tool turn.

## Known design tradeoffs

- Sessions are in-memory and expire only on disconnect or restart.
- No streaming; Ollama is called with `stream: False` for simplicity.
