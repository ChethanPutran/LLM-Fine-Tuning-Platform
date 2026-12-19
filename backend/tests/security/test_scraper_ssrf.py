"""ISS-0023: scrapers refuse private, loopback and link-local (cloud metadata) addresses, redirects included."""

from __future__ import annotations

from collections.abc import AsyncIterator

import aiohttp
import pytest
import pytest_asyncio
from aiohttp import web

from backend.core.engines.data_collection.sources import (
    BlockedAddressError,
    PoliteHttpClient,
    _refuse_private_literal,
    _refuse_private_redirect,
    is_public_address,
)


@pytest.mark.parametrize(
    ("address", "public"),
    [
        ("8.8.8.8", True),
        ("2606:4700:4700::1111", True),
        ("127.0.0.1", False),
        ("10.1.2.3", False),
        ("172.16.0.1", False),
        ("192.168.1.10", False),
        ("169.254.169.254", False),  # cloud metadata
        ("100.64.0.1", False),  # carrier-grade NAT
        ("0.0.0.0", False),
        ("::1", False),
        ("fe80::1%eth0", False),
        ("fd00::1", False),
        ("::ffff:127.0.0.1", False),
        ("224.0.0.1", False),
        ("not-an-ip", False),
    ],
)
def test_public_address_classification(address: str, public: bool) -> None:
    assert is_public_address(address) is public


@pytest_asyncio.fixture
async def local_server() -> AsyncIterator[int]:
    async def page(_: web.Request) -> web.Response:
        return web.Response(text="<html><body>internal</body></html>", content_type="text/html")

    async def bounce(_: web.Request) -> web.Response:
        raise web.HTTPFound("http://127.0.0.1:1/")

    app = web.Application()
    app.router.add_get("/", page)
    app.router.add_get("/bounce", bounce)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "127.0.0.1", 0)
    await site.start()
    port = site._server.sockets[0].getsockname()[1]  # type: ignore[union-attr]
    yield port
    await runner.cleanup()


def _client(allow_private: bool) -> PoliteHttpClient:
    return PoliteHttpClient(
        timeout=5, requests_per_second=100, max_concurrency=2, retries=0, allow_private=allow_private
    )


@pytest.mark.asyncio
@pytest.mark.parametrize("host", ["127.0.0.1", "localhost"])
async def test_loopback_is_refused_by_address_and_by_name(local_server: int, host: str) -> None:
    async with _client(allow_private=False) as http:
        with pytest.raises(BlockedAddressError):
            await http.request(f"http://{host}:{local_server}/")


@pytest.mark.asyncio
async def test_private_networks_can_be_allowed_explicitly(local_server: int) -> None:
    async with _client(allow_private=True) as http:
        body, _ = await http.request(f"http://127.0.0.1:{local_server}/")
    assert "internal" in body


@pytest.mark.asyncio
async def test_redirects_are_checked_on_every_hop(local_server: int) -> None:
    # Only the per-request hook: the first hop (a host name) passes it, the redirect to 127.0.0.1 must not.
    trace = aiohttp.TraceConfig()
    trace.on_request_start.append(_refuse_private_literal)
    trace.on_request_redirect.append(_refuse_private_redirect)
    async with aiohttp.ClientSession(trace_configs=[trace]) as session:
        with pytest.raises(BlockedAddressError, match=r"127\.0\.0\.1"):
            await session.get(f"http://localhost:{local_server}/bounce")
