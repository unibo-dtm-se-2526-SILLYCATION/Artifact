"""Start the authenticated API with a temporary signing key for local use."""

import os
import secrets

import uvicorn

from sillycation.adapters.api.app import create_app


def api_server() -> uvicorn.Server:
    os.environ["SILLYCATION_AUTH_ENABLED"] = "1"
    os.environ.setdefault("SILLYCATION_AUTH_SECRET", secrets.token_urlsafe(32))
    return uvicorn.Server(
        uvicorn.Config(
            create_app(),
            host=os.getenv("SILLYCATION_API_HOST", "127.0.0.1"),
            port=8000,
            proxy_headers=False,
        )
    )


if __name__ == "__main__":
    api_server().run()
