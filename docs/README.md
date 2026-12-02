# docs/

This directory contains the public demo site for im2mcp.

`docs/index.html` is a self-contained static page — no build step required.

## Hosting on GitHub Pages

1. Push the repository to GitHub.
2. Go to **Settings → Pages**.
3. Set **Source** to `Deploy from a branch`, branch `main`, folder `/docs`.
4. GitHub will publish the site at `https://resoajoe.github.io/im2mcp/`.

The page works as a pure static site. The playground section requires a running
local `client.py` to actually connect — it explains this inline.

## Local preview

```bash
# From the repo root:
python3 -m http.server 8080 --directory docs
open http://localhost:8080
```

## A note from the author

This idea was born at the Kiroween 2026 hackathon, built with Kiro and
Amazon Ergo by Joe Cox (http://x.com/santabarbarajoe). If you find the
concept useful, give it a star.
