"""Graphify MCP server over Streamable HTTP, plus a public /health route.

Railway healthchecks need a path that answers 2xx without credentials, but the
Graphify server rejects every request that lacks the API key. This wraps the
Graphify app so that only GET/HEAD /health is answered here (no data, no key
needed) and every other request, including /mcp and its key check, goes to
Graphify unchanged.

Usage: python serve_with_health.py <graph.json>   (reads PORT and GRAPHIFY_API_KEY)
"""

from __future__ import annotations

import os
import sys

HEALTH_PATH = "/health"
HEALTH_BODY = b'{"status":"ok"}'


def with_health(app, path: str = HEALTH_PATH):
    """Pure ASGI wrapper (keeps the MCP SSE stream untouched for other paths)."""

    async def wrapped(scope, receive, send):
        if scope["type"] == "http" and scope["path"] == path and scope["method"] in ("GET", "HEAD"):
            await send({
                "type": "http.response.start",
                "status": 200,
                "headers": [
                    (b"content-type", b"application/json"),
                    (b"content-length", str(len(HEALTH_BODY)).encode("ascii")),
                    (b"cache-control", b"no-store"),
                ],
            })
            body = b"" if scope["method"] == "HEAD" else HEALTH_BODY
            await send({"type": "http.response.body", "body": body})
            return
        await app(scope, receive, send)

    return wrapped


def main(argv: list[str]) -> None:
    import uvicorn
    from graphify.serve import _build_http_app  # pinned graphifyy version, see Dockerfile

    if len(argv) != 2:
        sys.exit("usage: serve_with_health.py <graph.json>")
    port = int(os.environ.get("PORT", "8080") or 8080)
    api_key = (os.environ.get("GRAPHIFY_API_KEY") or "").strip() or None
    app = _build_http_app(argv[1], host="0.0.0.0", port=port, api_key=api_key)
    uvicorn.run(with_health(app), host="0.0.0.0", port=port)


if __name__ == "__main__":
    main(sys.argv)
