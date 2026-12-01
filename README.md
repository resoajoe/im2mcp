# IM2MCP
**Chat with anything.**

IM2MCP resurrects the mostly forgotten `im:` internet standard from 2004 and
connects it to MCP, turning anything into a conversation. An easy address to
chat with websites, machines and apps.

```
im:hello@localhost
        ↓
    MCP server
        ↓
   Conversation
```

> **Independent experiment.** IM2MCP is inspired by [RFC 3860][rfc3860] but
> is not an official extension to the IM URI scheme or the
> [MCP specification][mcp-spec]. It is not affiliated with or endorsed by the
> IETF, Anthropic, or any AI provider.

---

## The idea

RFC 3860 defined `im:` URIs for instant messaging in 2004. Almost nobody uses
them. The [Model Context Protocol][mcp-spec] defines a standard way for AI
agents to discover and call tools.

IM2MCP proposes one tiny convention to connect them:

| IM address | MCP endpoint |
|---|---|
| `im:hello@example.com` | `https://example.com/mcp/hello` |
| `im:hello@localhost` | `http://localhost:8000/mcp/hello` |

That's the entire invention. Everything else is standard MCP.

Anything with an MCP endpoint could have a conversation address.

---

## Quick start

**Requirements:** Python 3.12+, [Ollama][ollama] with a tool-capable model.

```bash
# 1. Clone
git clone https://github.com/YOUR-USERNAME/im2mcp.git
cd im2mcp

# 2. Install dependencies
python3 -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# 3. Pull a model (once)
ollama pull qwen2.5:7b

# 4. Start the demo MCP server (terminal 1)
python server.py

# 5. Start the chat client (terminal 2)
python client.py

# 6. Open in browser
open http://127.0.0.1:3000
```

Enter `im:hello@localhost` and press **Connect**.

---

## Configuring the AI model

Set environment variables before starting `client.py`:

```bash
export OLLAMA_MODEL=llama3.2        # any tool-capable Ollama model
export OLLAMA_BASE_URL=http://127.0.0.1:11434
python client.py
```

Models with reliable tool-calling: `qwen2.5:7b`, `llama3.2`, `mistral-nemo`.

> **Windows note:** the server uses Python's `datetime.day` for date formatting, so it works on all platforms without flags like `%-d`.

---

## Publishing a compatible MCP endpoint

Any MCP server reachable via Streamable HTTP transport works. With the
official Python SDK:

```python
from mcp.server.mcpserver import MCPServer
import uvicorn

mcp = MCPServer(name="my-server")

@mcp.tool(description="Says hello.")
def hello(name: str = "world") -> str:
    return f"Hello, {name}!"

if __name__ == "__main__":
    app = mcp.streamable_http_app(
        streamable_http_path="/mcp/{path:path}",
        host="127.0.0.1",
    )
    uvicorn.run(app, host="127.0.0.1", port=8000)
```

Your server is then reachable at `im:hello@localhost`.

---

## Example IM hyperlink

```html
<a href="im:hello@localhost">Chat with hello@localhost</a>
```

[`im:hello@localhost`](im:hello@localhost)

---

## Running the tests

```bash
python -m pytest
```

All tests are in `tests/`. The integration suite starts a real MCP server
in-process and verifies tool discovery and execution over Streamable HTTP.

**Untested functionality:** Ollama integration and the browser UI are not
covered by automated tests. Manual verification is required.

---

## Security limitations

- Binds to `127.0.0.1` only. Not suitable for networked or production use.
- The demo client only connects to `localhost`. Remote address resolution
  demonstrates the URL-construction convention without making outbound
  connections.
- MCP tool descriptions and responses are untrusted data. Review servers
  before connecting.

See [SECURITY.md](SECURITY.md) for the full threat model.

---

## Dependencies and licences

| Package | Licence |
|---|---|
| [mcp](https://pypi.org/project/mcp/) | MIT |
| [httpx](https://pypi.org/project/httpx/) | BSD |
| [starlette](https://pypi.org/project/starlette/) | BSD |
| [uvicorn](https://pypi.org/project/uvicorn/) | BSD |
| [pytest](https://pypi.org/project/pytest/) | MIT (test only) |
| [pytest-asyncio](https://pypi.org/project/pytest-asyncio/) | Apache 2.0 (test only) |

---

## References

- [RFC 3860 — The `im:` URI Scheme][rfc3860]
- [Model Context Protocol Specification][mcp-spec]
- [Ollama][ollama]

[rfc3860]: https://www.rfc-editor.org/rfc/rfc3860
[mcp-spec]: https://modelcontextprotocol.io/specification
[ollama]: https://ollama.com
