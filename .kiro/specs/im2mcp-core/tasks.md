# Tasks — im2mcp-core

> Newly authored for Kiroween 2026. Records the current state and the defects
> found and fixed while preparing the Kiroween submission.
>
> The application itself was built with Kiro CLI across multiple sessions and
> models. These tasks were written retrospectively from the code and tests.

## Done

- [x] Implement `resolver.py` with strict `im:` validation.
- [x] Implement `server.py` with the official MCP SDK and three tools.
- [x] Implement `client.py` with dynamic tool discovery and Ollama chat.
- [x] Implement the vanilla web client and embeddable widget.
- [x] Add resolver, MCP integration and client tests.
- [x] Document security controls in `SECURITY.md`.

## Fixed during Kiroween preparation

- [x] Connect failed on every attempt: SDK 2.3.0 exposes `input_schema`,
      not `inputSchema`; the broad exception handler hid the real cause.
      Added regression tests in `tests/test_client.py`.
- [x] Disconnect button never appeared: setting `style.display = ''` falls
      back to the stylesheet's `display: none`; changed to `inline-block` in
      `index.html`, `im2mcp.js`, and `docs/index.html`.
- [x] CORS preflight returned 400 because it shared a route with POST.
- [x] Cross-site "simple" POSTs could change state; added origin and
      content-type guards before state changes.
- [x] Allow one real public MCP endpoint via an explicit allowlist so the
      convention can be demonstrated across the internet; keep all other
      public hosts rejected. Capture a real session for the demo page.

## Next

- [ ] Decide whether the demo should stream model output.
- [ ] Evaluate session expiry for long-running local demos.
