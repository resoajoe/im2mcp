"""
resolver.py — IM address to MCP endpoint URL converter.

Convention:
  im:hello@example.com  → https://example.com/mcp/hello
  im:hello@localhost    → http://localhost:8000/mcp/hello

The local-part is an optional name for the conversation. It is not a
discovery mechanism: real servers publish their own MCP URL, and the
mapping from a public IM host to that URL is configuration, not a guess.
The convention does not define a messaging protocol, discovery service or
transport.

RFC 3860 defines the im: URI scheme for instant messaging.
This module maps it to MCP endpoints as an independent experiment;
it is not an official extension to RFC 3860 or the MCP specification.
"""

import re

# Only the loopback demo target is permitted for actual connections.
ALLOWED_DEMO_HOST = "localhost"
DEMO_PORT = 8000

# Public IM hosts the demo may connect to, mapped to the MCP URL each server
# actually publishes. This is deliberately explicit configuration: real
# servers choose their own endpoint paths (for example, compare.ac serves MCP
# at /api/mcp, not /mcp), so the convention must never invent a path.
#
# This is an allowlist, not arbitrary URL fetching. Adding an entry is a
# deliberate code change, and resolve() itself still rejects all
# non-localhost hosts.
PUBLIC_DEMO_ENDPOINTS = {
    "compare.ac": "https://compare.ac/api/mcp",
}

# im: URI validation: local-part@host, no path, query or unusual chars.
# Local-part: alphanumeric plus _ - . only (deliberately narrower than RFC 2822
# to prevent injection via / ? # and other shell-significant characters).
# Host: proper DNS label syntax — alphanumeric with internal hyphens, no port.
_IM_RE = re.compile(
    r"^im:(?P<local>[A-Za-z0-9][A-Za-z0-9_.-]*[A-Za-z0-9]|[A-Za-z0-9])"
    r"@(?P<host>[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?(?:\.[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?)*)$"
)


class IMResolverError(ValueError):
    """Raised when an IM address is invalid or not permitted."""


def resolve(address: str, *, allow_remote: bool = False) -> str:
    """Convert an IM address to an MCP endpoint URL.

    Args:
        address: An im: URI such as ``im:hello@localhost``.
        allow_remote: When False (the default) only ``localhost`` is
            accepted as a destination.  Pass True only in tests that
            exercise the URL-construction logic without making network
            connections.

    Returns:
        The corresponding MCP endpoint URL.

    Raises:
        IMResolverError: If the address is malformed or the destination
            is not permitted.
    """
    if not isinstance(address, str):
        raise IMResolverError("Address must be a string.")

    address = address.strip()

    if not address.startswith("im:"):
        raise IMResolverError("Address must start with 'im:'.")

    m = _IM_RE.match(address)
    if not m:
        raise IMResolverError(
            f"Invalid IM address '{address}'. "
            "Expected format: im:name@host (letters, digits and common symbols only)."
        )

    local = m.group("local")
    host = m.group("host").lower()

    # Secondary check: the regex allows internal dots so 'a..b' can still match.
    # Reject any local-part containing consecutive dots (path traversal pattern).
    if ".." in local:
        raise IMResolverError("Path traversal in local part is not allowed.")

    if not allow_remote and host != ALLOWED_DEMO_HOST:
        raise IMResolverError(
            f"Connections to '{host}' are not permitted in this demo. "
            f"Only '{ALLOWED_DEMO_HOST}' is allowed."
        )

    if host == ALLOWED_DEMO_HOST:
        return f"http://{host}:{DEMO_PORT}/mcp/{local}"

    # Remote (allow_remote=True, documentation / test use only — no network
    # connection is made by this function).
    return f"https://{host}/mcp/{local}"


def resolve_demo(address: str) -> str:
    """Resolve an address for the demo client.

    Permits loopback plus the explicit ``PUBLIC_DEMO_ENDPOINTS`` map, so the
    demo can show the convention working against real public MCP servers.
    All other remote hosts remain rejected.

    For a mapped host the local-part is only a label; the returned URL is the
    endpoint that server publishes. This function only constructs or looks up
    a URL — it does not fetch anything.
    """
    if isinstance(address, str):
        m = _IM_RE.match(address.strip())
        if m:
            host = m.group("host").lower()
            if host in PUBLIC_DEMO_ENDPOINTS:
                return PUBLIC_DEMO_ENDPOINTS[host]
    return resolve(address)
