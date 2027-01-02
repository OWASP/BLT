"""Caller-supplied IDs must not change the API path or query, and remote binds need a token."""

import asyncio

import httpx
import pytest

from blt_mcp import prompts, server, server_base, v2_resources

BAD_IDS = ["../test?a=b", "1/../../users", "1?x=y", "1#f", "1&x=y", "..", ".", "%2e%2e", "a\\b", "", "1\n2"]


@pytest.fixture
def requests_seen(monkeypatch):
    seen = []

    def handler(request):
        seen.append(request.url.raw_path.decode())
        return httpx.Response(200, text="{}")

    # build_request normalises the URL the way a real request would.
    builder = httpx.AsyncClient(base_url="https://api.example")

    class Client:
        async def get(self, path):
            request = builder.build_request("GET", path)
            response = handler(request)
            response.request = request
            return response

    client = Client()
    monkeypatch.setattr(server_base, "http_client", client)
    return seen


@pytest.mark.parametrize("bad", BAD_IDS)
@pytest.mark.parametrize(
    "call",
    [
        prompts.plan_remediation,
        prompts.review_contribution,
        server.get_issue,
        server.list_repo_issues,
        v2_resources.v2_get_bug,
        v2_resources.v2_get_organization_stats,
    ],
)
def test_unsafe_ids_send_no_request(call, bad, requests_seen):
    with pytest.raises(ValueError):
        asyncio.run(call(bad))
    assert requests_seen == []


def test_ordinary_ids_reach_the_api(requests_seen):
    asyncio.run(prompts.plan_remediation("123"))
    asyncio.run(prompts.review_contribution("a b"))
    asyncio.run(v2_resources.v2_search_bugs("xss&page=2"))
    assert requests_seen == ["/bugs/123", "/bugs/a%20b", "/v2/bugs/search?q=xss%26page%3D2"]


@pytest.mark.parametrize("host", ["0.0.0.0", "::", "192.0.2.1", "mcp.example"])
def test_remote_bind_without_token_is_refused(host, monkeypatch):
    monkeypatch.delenv("BLT_MCP_TOKEN", raising=False)
    monkeypatch.setattr(server.mcp, "run", lambda **_: pytest.fail("server started"))
    with pytest.raises(SystemExit, match="BLT_MCP_TOKEN"):
        server.main(transport="sse", host=host)


@pytest.mark.parametrize(
    "host, token, allow", [("127.0.0.1", "", False), ("0.0.0.0", "t", False), ("0.0.0.0", "", True)]
)
def test_allowed_binds_start(host, token, allow, monkeypatch):
    monkeypatch.setenv("BLT_MCP_TOKEN", token)
    monkeypatch.setattr(server, "_apply_token_auth_middleware", lambda: None)
    started = []
    monkeypatch.setattr(server.mcp, "run", lambda **kwargs: started.append(kwargs))
    server.main(transport="sse", host=host, allow_unauthenticated=allow)
    assert started == [{"transport": "sse"}]
