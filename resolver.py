"""
resolver.py — IM address to MCP endpoint URL converter.

Convention:
  im:hello@example.com  → https://example.com/mcp/hello
  im:hello@localhost    → http://localhost:8000/mcp/hello

RFC 3860 defines the im: URI scheme for instant messaging.
This module maps it to MCP endpoints as an independent experiment;
it is not an official extension to RFC 3860 or the MCP specification.
"""

import re

# Only the loopback demo target is permitted for actual connections.
ALLOWED_DEMO_HOST = "localhost"
DEMO_PORT = 8000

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
