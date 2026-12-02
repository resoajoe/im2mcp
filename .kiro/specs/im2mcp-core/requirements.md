# Requirements — im2mcp-core

> Newly authored for Kiroween 2026. Derived from the existing implementation
> and test suite; not a historical artifact.

## Resolver

### Address validation

WHEN a user submits an IM address
THE SYSTEM SHALL accept only the form `im:<local>@<host>` where `local` uses
letters, digits, `_`, `-`, `.` and `host` uses DNS label syntax.

WHEN an address contains path traversal (`..`), encoded separators, null
bytes, ports, query strings or spaces
THE SYSTEM SHALL reject it with a descriptive `IMResolverError`.

### Endpoint mapping

WHEN a valid address uses host `localhost`
THE SYSTEM SHALL map it to `http://localhost:8000/mcp/<local>`.

WHEN a valid address uses any other host
THE SYSTEM SHALL map it to `https://<host>/mcp/<local>` for convention
purposes without making an outbound connection.

WHEN the caller has not explicitly opted into remote resolution
THE SYSTEM SHALL reject non-localhost hosts.

## MCP server

WHEN a client connects over Streamable HTTP
THE SYSTEM SHALL expose exactly three tools: `hello`, `get_time`, `roll_dice`.

WHEN an MCP client other than the bundled chat client connects
THE SYSTEM SHALL remain independently usable (standard MCP only).

## Chat client

WHEN a user connects with `im:hello@localhost`
THE SYSTEM SHALL discover tools dynamically and SHALL NOT hardcode tool names.

WHEN the model requests a tool call
THE SYSTEM SHALL execute it through MCP and display the actual call and result.

WHEN a tool result is untrusted
THE SYSTEM SHALL treat it as data and SHALL NOT execute it as instructions or
code.

## Chat client — safety

WHEN a request originates from a non-allowlisted origin
THE SYSTEM SHALL reject it before changing state.

WHEN a request body exceeds the configured size or a conversation exceeds
the tool-iteration limit
THE SYSTEM SHALL stop and report the limit.

## Non-functional

- No API keys, no cloud dependency, no telemetry.
- All demo services bind to loopback.
- No database and no frontend build system.
