---
inclusion: always
---

# IM2MCP product context

IM2MCP is a proof of concept that resurrects the `im:` URI scheme (RFC 3860,
2004) and maps it to MCP endpoints:

- `im:hello@example.com` → `https://example.com/mcp/hello`
- `im:hello@localhost` → `http://localhost:8000/mcp/hello`

The whole invention is that one mapping. Everything else should remain
standard MCP. Do not add new protocols, discovery services, or transports.

It is an independent experiment, not an IETF or MCP standards extension, and
not endorsed by any AI provider. Keep the README and UI honest about that.

The audience is developers who want to understand the idea in under a minute.
Favor clarity over features.
