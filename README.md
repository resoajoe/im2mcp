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

The local-part (`hello`) is a name for the conversation. It is **not** a
discovery mechanism: real MCP servers publish their own endpoint URL, so the
mapping from a public IM host to that URL is explicit configuration, not a
guessed path. The demo ships with exactly one public endpoint allowlisted
(`compare.ac`); adding another is a deliberate code change, not arbitrary URL
fetching.

That's the entire invention. Everything else is standard MCP.

Anything with an MCP endpoint could have a conversation address.

---

## Quick start

**Requirements:** Python 3.12+, [Ollama][ollama] with a tool-capable model.

```bash
# 1. Clone
git clone https://github.com/resoajoe/im2mcp.git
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

The demo also allows one real public server, so the same idea works across
the internet:

```
im:hello@compare.ac  →  https://compare.ac/api/mcp
```

That connection is allowlisted and limited to the single public endpoint.
All other public hosts are rejected. Your message and the tool arguments the
model generates are sent to that third-party server.

---

## Configuring the AI model

Set environment variables before starting `client.py`:

```bash
export OLLAMA_MODEL=llama3.2        # any tool-capable Ollama model
export OLLAMA_BASE_URL=http://127.0.0.1:11434
python client.py
```

Models with reliable tool-calling: `qwen2.5:7b`, `llama3.2`, `mistral-nemo`.

---

## Integrate

### Copy the resolver — Python

`resolver.py` has no dependencies beyond the standard library. Copy it into
any Python project:

```python
from resolver import resolve, IMResolverError

try:
    url = resolve("im:hello@localhost")
    # → "http://localhost:8000/mcp/hello"
except IMResolverError as e:
    print(f"Invalid address: {e}")

# Remote addresses (URL construction only — no connection made):
url = resolve("im:assistant@example.com", allow_remote=True)
# → "https://example.com/mcp/assistant"
```

### Publish your own MCP server

Any MCP server on Streamable HTTP transport works with IM2MCP clients. Mount
the handler at `/mcp/{path}` on your domain and you're done:

```python
from mcp.server.mcpserver import MCPServer
import uvicorn

mcp = MCPServer(name="my-server")

@mcp.tool(description="Returns a greeting.")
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

### Drop-in browser widget — JavaScript

`im2mcp.js` is a plain ES module. No build step, no npm, no dependencies.
Copy it next to your HTML file:

```html
<div id="chat" style="height: 500px"></div>

<script type="module">
  import { Im2MCPWidget } from './im2mcp.js';

  new Im2MCPWidget({
    container:    document.getElementById('chat'),
    api:          'http://127.0.0.1:3000', // running client.py
    address:      'im:hello@localhost',    // optional pre-fill
    theme:        'auto',                  // 'light' | 'dark' | 'auto'
    accent:       '#0066cc',
    borderRadius: '12px',
  });
</script>
```

Override any visual property with CSS custom properties on the container:

```css
#chat {
  --im2mcp-accent:   #0066cc;
  --im2mcp-bg:       #ffffff;
  --im2mcp-fg:       #111111;
  --im2mcp-border:   #dddddd;
  --im2mcp-radius:   12px;
}
```

Listen to widget events:

```js
widget
  .on('connect',    ({ address, tools }) => console.log('connected', tools))
  .on('message',    ({ text, reply })    => console.log(text, '→', reply))
  .on('disconnect', ()                   => console.log('disconnected'));
```

### Resolver — JavaScript only

```js
import { resolve, resolveDemo, IMResolverError } from './im2mcp.js';

const url = resolve('im:hello@localhost');
// → 'http://localhost:8000/mcp/hello'

// The demo may also resolve the one explicitly allowlisted public endpoint:
const publicUrl = resolveDemo('im:hello@compare.ac');
// → 'https://compare.ac/api/mcp'

// The strict resolver always rejects public hosts.
```

### Link with an `im:` hyperlink

Once a user registers IM2MCP as their `im:` protocol handler, any page can
link directly to a conversation:

```html
<a href="im:hello@localhost">Chat with hello@localhost</a>
```

---

## Demo site

`docs/index.html` is a self-contained public landing page and interactive
widget playground. Host it on GitHub Pages:

1. Push the repository to GitHub.
2. Go to **Settings → Pages → Source**: branch `main`, folder `/docs`.
3. Your site is live at `https://resoajoe.github.io/im2mcp/`.

Preview locally:

```bash
python3 -m http.server 8080 --directory docs
open http://localhost:8080
```

---

## Running the tests

```bash
python -m pytest
```

All tests are in `tests/`. The integration suite starts a real MCP server
in-process and verifies tool discovery and execution over Streamable HTTP.

**Verified manually:** real conversations with local `qwen2.5:7b`, including
against the public server at `https://compare.ac/api/mcp`. A recording of one
of those sessions is embedded in the demo site under "A real conversation".

---

## Built with Kiro

This project was built with **Kiro CLI**. The resolver, server, chat client,
browser SDK, demo site, tests, documentation, and security hardening were all
written through Kiro CLI sessions, using more than one model along the way.
Kiro's AI capabilities were central to the project, not incidental.

Kiro artifacts live in [`.kiro/`](.kiro/). That directory's README explains
the provenance honestly: the original development was conversational through
the CLI, and the specs, steering docs and hooks in `.kiro/` were authored for
the Kiroween 2026 submission rather than recovered from earlier work.

---

## Security limitations

- Binds to `127.0.0.1` only. Not suitable for networked or production use.
- The demo client connects to `localhost` plus one explicitly allowlisted
  public endpoint (`https://compare.ac/api/mcp`) so the convention can be
  demonstrated against a real server. All other public hosts are rejected.
  That one connection sends your chat message and tool arguments to a
  third-party server; review its privacy policy before using it.
- MCP tool descriptions and responses are untrusted data. Review servers
  before connecting.

See [SECURITY.md](SECURITY.md) for the full threat model.

---

## Repository layout

```
im2mcp/
├── resolver.py        — im: address → MCP URL (Python, copy-pasteable)
├── server.py          — demo MCP server (hello, get_time, roll_dice)
├── client.py          — chat client backend (Starlette + Ollama)
├── index.html         — local dev chat UI
├── im2mcp.js          — browser SDK (resolver + widget, ES module)
├── docs/
│   ├── index.html     — public demo site (GitHub Pages)
│   └── transcript.json — source for the recorded real conversation
├── tests/
│   ├── test_resolver.py
│   ├── test_mcp_integration.py
│   └── test_client.py
├── .kiro/                 — Kiro specs, steering, and hooks
├── requirements.txt
├── README.md
├── LICENSE
└── SECURITY.md
```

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
