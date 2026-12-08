import os
from collections.abc import AsyncIterator, Mapping
from contextlib import asynccontextmanager

from fastapi import FastAPI
from supervaizer.common import ApiSuccess
from supervaizer.server import API_VERSION, VERSION
from supervaizer.studio_handshake import (
    validate_registration_handshake,
    validate_studio_a2a_workspace_authorization,
)

from supervaizer_control import AGENT_VERSION, app, sv_server

# Expose the FastAPI app instance
__all__ = ["app"]


_controller_lifespan = app.router.lifespan_context


@asynccontextmanager
async def _studio_lifespan(
    application: FastAPI,
) -> AsyncIterator[Mapping[str, object] | None]:
    account = sv_server.supervisor_account
    if os.getenv("VERCEL") == "1" and account is not None:
        validate_studio_a2a_workspace_authorization(sv_server)
        result = await account.register_server(sv_server)
        if not isinstance(result, ApiSuccess):
            raise RuntimeError("Vercel controller registration with Studio failed")
        validate_registration_handshake(sv_server, result)

    async with _controller_lifespan(application) as state:
        yield state


app.router.lifespan_context = _studio_lifespan


@app.get("/api/context")
def api_context() -> dict:
    """Return context for the home page (version, base URLs, show_admin)."""
    base = (
        sv_server.public_url
        or f"{sv_server.scheme}://{sv_server.host}:{sv_server.port}"
    )
    return {
        "agent_version": AGENT_VERSION,
        "version": VERSION,
        "api_version": API_VERSION,
        "base": base,
        "public_url": sv_server.public_url or base,
        "full_url": f"{sv_server.scheme}://{sv_server.host}:{sv_server.port}",
        "show_admin": bool(sv_server.api_key),
    }
