# Security

## Scope

IM2MCP is a local proof-of-concept. It is not designed or reviewed for
production deployment.

## Design constraints

| Property | Implementation |
|---|---|
| Network binding | All services bind to `127.0.0.1` only. |
| Allowed destinations | Loopback only. `resolve_demo()` adds one explicitly configured public endpoint (`https://compare.ac/api/mcp`); `resolve()` remains loopback-only unless `allow_remote=True` is passed for URL-construction tests. |
| Input validation | IM addresses are validated against a strict regex. Path traversal, null bytes, ports, query strings and unexpected characters are rejected. Consecutive dots in the local-part are caught by a secondary check. |
| DNS rebinding | The client backend validates `Host` and `Origin` headers via Starlette's `TrustedHostMiddleware`. |
| CORS | `http://127.0.0.1:3000`, `http://localhost:3000`, and `https://resoajoe.github.io` are accepted; all other origins are denied. `Vary: Origin` and `Access-Control-Allow-Private-Network: true` are set (the latter satisfies Chrome's Private Network Access requirement when the GitHub Pages demo calls the local backend). |
| Redirects | The MCP SDK does not follow cross-origin redirects. |
| Tool name whitelist | Ollama-requested tool names are validated against the list discovered at connect time. Unknown names are returned as errors to the model, not forwarded to the MCP server. |
| History sanitisation | Only `user`, `assistant` and `tool` roles are forwarded to Ollama. Any injected `system` entries in the client-supplied history are stripped. |
| Request body size | POST bodies over 128 KB are rejected with 413 before JSON parsing. |
| Message length | User messages over 4 000 characters are rejected. |
| History size | History is trimmed to the most recent 40 messages per turn. |
| Session cap | At most 50 concurrent in-memory sessions are allowed. |
| Tool loop limit | Chat turns are capped at 10 tool-call iterations. |
| Timeouts | All MCP and Ollama requests time out after 30 seconds. |
| Secrets | No API keys, tokens or credentials are used or stored anywhere. |
| Shell execution | No `subprocess`, `os.system` or equivalent is called. |

## Known limitations

- **No authentication.** Any process on the same machine can reach the
  client backend on port 3000 and the MCP server on port 8000.
- **MCP responses are untrusted data**, but they are passed verbatim to
  Ollama. A malicious MCP server could attempt prompt injection via tool
  output.
- **Ollama model outputs are not sanitised** before display. They are
  rendered as plain text in the browser, so XSS is not possible, but
  misleading content is.
- **One third-party connection.** The demo allowlists a single public MCP
  server (`https://compare.ac/api/mcp`) so the convention can be shown
  working across the internet. When you connect to it, your chat messages
  and the tool arguments the model generates are sent to that third party.
  Review its privacy policy before entering anything sensitive. No other
  public host is reachable.
- **Tool descriptions** from an MCP server could contain misleading
  content. Review the server you connect to before using it.

## Reporting a vulnerability

This is an experimental project. If you find a security issue, please
open a GitHub issue marked **[SECURITY]**. Do not include exploit code
in public issues.
