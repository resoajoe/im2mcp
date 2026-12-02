"""Tests for resolver.py — IM address to MCP URL conversion."""

import pytest

from resolver import resolve, IMResolverError, DEMO_PORT


# ── Valid addresses ───────────────────────────────────────────────────────

def test_localhost_basic():
    url = resolve("im:hello@localhost")
    assert url == f"http://localhost:{DEMO_PORT}/mcp/hello"


def test_localhost_strips_whitespace():
    url = resolve("  im:hello@localhost  ")
    assert url == f"http://localhost:{DEMO_PORT}/mcp/hello"


def test_localhost_alphanumeric_local():
    url = resolve("im:get_time@localhost")
    assert url == f"http://localhost:{DEMO_PORT}/mcp/get_time"


def test_localhost_uppercase_host_normalised():
    url = resolve("im:hello@LOCALHOST")
    assert url == f"http://localhost:{DEMO_PORT}/mcp/hello"


def test_remote_allow_remote_flag():
    url = resolve("im:assistant@example.com", allow_remote=True)
    assert url == "https://example.com/mcp/assistant"


def test_remote_reserved_domain():
    url = resolve("im:bot@example.org", allow_remote=True)
    assert url == "https://example.org/mcp/bot"


def test_local_part_symbols():
    url = resolve("im:hello.world@localhost")
    assert url == f"http://localhost:{DEMO_PORT}/mcp/hello.world"


def test_local_part_hyphen():
    url = resolve("im:hello-world@localhost")
    assert url == f"http://localhost:{DEMO_PORT}/mcp/hello-world"


def test_local_part_underscore():
    url = resolve("im:hello_world@localhost")
    assert url == f"http://localhost:{DEMO_PORT}/mcp/hello_world"


# ── Invalid / rejected addresses ─────────────────────────────────────────

def test_missing_im_prefix():
    with pytest.raises(IMResolverError, match="must start with"):
        resolve("hello@localhost")


def test_missing_at():
    with pytest.raises(IMResolverError, match="Invalid IM address"):
        resolve("im:helloexample.com")


def test_empty_string():
    with pytest.raises(IMResolverError):
        resolve("")


def test_non_string():
    with pytest.raises(IMResolverError, match="must be a string"):
        resolve(42)  # type: ignore[arg-type]


def test_path_traversal_in_local():
    with pytest.raises(IMResolverError, match="Path traversal|Invalid IM address"):
        resolve("im:../etc/passwd@localhost")


def test_slash_in_local():
    with pytest.raises(IMResolverError, match="Invalid IM address"):
        resolve("im:foo/bar@localhost")


def test_consecutive_dots_in_local():
    # Passes the regex (a..b is valid chars) but caught by the downstream check.
    with pytest.raises(IMResolverError, match="Path traversal"):
        resolve("im:a..b@localhost")


def test_remote_blocked_by_default():
    with pytest.raises(IMResolverError, match="not permitted"):
        resolve("im:hello@example.com")


def test_space_in_address():
    with pytest.raises(IMResolverError, match="Invalid IM address"):
        resolve("im:hello world@localhost")


def test_query_string_rejected():
    with pytest.raises(IMResolverError, match="Invalid IM address"):
        resolve("im:hello@localhost?foo=bar")


def test_scheme_injection():
    with pytest.raises(IMResolverError, match="Invalid IM address"):
        resolve("im:hello@localhost:9999/evil")


def test_null_byte_rejected():
    with pytest.raises(IMResolverError, match="Invalid IM address"):
        resolve("im:hello\x00@localhost")


# ── Demo endpoint allowlist ───────────────────────────────────────────────

def test_resolve_demo_allows_public_endpoint():
    from resolver import resolve_demo
    assert resolve_demo("im:hello@compare.ac") == "https://compare.ac/api/mcp"


def test_resolve_demo_local_part_is_only_a_label_for_public_hosts():
    from resolver import resolve_demo
    # The server publishes /api/mcp; the local-part must not invent a path.
    assert resolve_demo("im:any-name@compare.ac") == "https://compare.ac/api/mcp"


def test_resolve_demo_still_rejects_arbitrary_remote_hosts():
    from resolver import resolve_demo
    with pytest.raises(IMResolverError, match="not permitted"):
        resolve_demo("im:hello@evil.example")


def test_strict_resolve_still_rejects_public_host():
    with pytest.raises(IMResolverError, match="not permitted"):
        resolve("im:hello@compare.ac")


def test_resolve_demo_still_supports_localhost():
    from resolver import resolve_demo
    assert resolve_demo("im:hello@localhost") == f"http://localhost:{DEMO_PORT}/mcp/hello"
