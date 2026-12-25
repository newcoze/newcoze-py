import httpx
import pytest

from newcoze import (
    AsyncClient,
    AsyncTokenAuth,
    Client,
    DatasetRef,
    SearchType,
    TokenAuth,
)


TEST_BASE_URL = "https://api.newcoze.test"


class TestDatasets:
    def test_list_and_retrieve(self, respx_mock):
        client = Client(auth=TokenAuth(token="ncz_token"), base_url=TEST_BASE_URL)
        respx_mock.get("/v1/datasets").mock(
            httpx.Response(
                200,
                json={
                    "code": 0,
                    "msg": "",
                    "data": {
                        "total_count": 1,
                        "dataset_list": [
                            {
                                "dataset_id": "1000001",
                                "name": "FAQ",
                                "description": "",
                                "icon_uri": "",
                                "latest_version": "v1.0.2",
                                "latest_release_id": "8001",
                                "doc_count": 5,
                                "slice_count": 100,
                            }
                        ],
                    },
                },
            )
        )
        route = respx_mock.post("/v1/datasets/retrieve").mock(
            httpx.Response(
                200,
                json={
                    "code": 0,
                    "msg": "",
                    "data": {
                        "chunks": [
                            {
                                "slice_id": "s-1",
                                "document_id": "d-1",
                                "document_name": "guide.md",
                                "dataset_id": "1000001",
                                "content": "answer chunk",
                                "context_content": "before\nanswer chunk\nafter",
                                "score": 0.9,
                                "version": "v1.0.0",
                                "release_id": "8001",
                                "manifest_hash": "mh-1",
                                "extra": {},
                            }
                        ],
                        "resolved": [
                            {
                                "dataset_id": "1000001",
                                "version": "v1.0.0",
                                "release_id": "8001",
                                "manifest_hash": "mh-1",
                            }
                        ],
                    },
                },
            )
        )

        page = client.datasets.list(name="FAQ")
        assert page.total == 1
        assert page.items[0].dataset_id == "1000001"
        assert page.items[0].latest_version == "v1.0.2"
        assert "format_type" not in (respx_mock.calls[0].request.url.params or {})

        res = client.datasets.retrieve(
            datasets=[DatasetRef(dataset_id="1000001", version="v1.0.0")],
            query="how to start",
            search_type=SearchType.HYBRID,
            top_k=5,
        )
        assert len(res.chunks) == 1
        assert res.chunks[0].slice_id == "s-1"
        assert res.chunks[0].version == "v1.0.0"
        assert res.chunks[0].context_content == "before\nanswer chunk\nafter"
        assert res.resolved and res.resolved[0].release_id == "8001"
        import json as _json

        body = _json.loads(route.calls[0].request.content.decode("utf-8"))
        assert body["datasets"] == [{"dataset_id": "1000001", "version": "v1.0.0"}]
        assert "dataset_ids" not in body

    def test_list_versions_and_validation(self, respx_mock):
        client = Client(auth=TokenAuth(token="ncz_token"), base_url=TEST_BASE_URL)
        respx_mock.get("https://api.newcoze.test/v1/datasets/1000001/versions").mock(
            httpx.Response(
                200,
                json={
                    "code": 0,
                    "msg": "",
                    "data": {
                        "total_count": 1,
                        "versions": [
                            {
                                "dataset_id": "1000001",
                                "version": "v1.0.0",
                                "release_id": "8001",
                                "doc_count": 1,
                                "slice_count": 10,
                                "manifest_hash": "mh-v1",
                                "published_at": 1766400000000,
                            }
                        ],
                    },
                },
            )
        )
        data = client.datasets.list_versions("1000001")
        assert data.total_count == 1
        assert data.versions[0].manifest_hash == "mh-v1"
        assert data.versions[0].published_at == 1766400000000

        with pytest.raises(ValueError):
            client.datasets.retrieve(datasets=[], query="x")
        with pytest.raises(ValueError):
            client.datasets.list_versions("bad/id")

        # version omitted -> sent without version, server decides (no forced local version check)
        r2 = respx_mock.post("/v1/datasets/retrieve").mock(
            httpx.Response(200, json={"code": 0, "msg": "", "data": {"chunks": []}})
        )
        out = client.datasets.retrieve(datasets=[{"dataset_id": "1000001"}], query="x")
        assert out.chunks == []
        import json as _json

        body2 = _json.loads(r2.calls[0].request.content.decode("utf-8"))
        assert body2["datasets"] == [{"dataset_id": "1000001"}]

    @pytest.mark.asyncio
    async def test_async_retrieve(self, respx_mock):
        client = AsyncClient(auth=AsyncTokenAuth(token="ncz_token"), base_url=TEST_BASE_URL)
        route = respx_mock.post("/v1/datasets/retrieve").mock(
            httpx.Response(200, json={"code": 0, "msg": "", "data": {"chunks": [], "resolved": []}})
        )
        res = await client.datasets.retrieve(datasets=[{"dataset_id": "1000001"}], query="q")
        assert res.chunks == []
        import json as _json

        body = _json.loads(route.calls[0].request.content.decode("utf-8"))
        assert body["datasets"] == [{"dataset_id": "1000001"}]
        assert "dataset_ids" not in body
        with pytest.raises(ValueError):
            await client.datasets.retrieve(datasets=[], query="q")

    @pytest.mark.asyncio
    async def test_list_versions_async(self, respx_mock):
        client = AsyncClient(auth=AsyncTokenAuth(token="ncz_token"), base_url=TEST_BASE_URL)
        respx_mock.get("https://api.newcoze.test/v1/datasets/1000001/versions").mock(
            httpx.Response(
                200,
                json={
                    "code": 0,
                    "msg": "",
                    "data": {
                        "total_count": 1,
                        "versions": [
                            {
                                "dataset_id": "1000001",
                                "version": "v1.0.0",
                                "release_id": "8001",
                                "doc_count": 1,
                                "slice_count": 10,
                                "manifest_hash": "mh-async",
                                "published_at": 1766400000000,
                            }
                        ],
                    },
                },
            )
        )
        data = await client.datasets.list_versions("1000001", page_num=1, page_size=20)
        assert data.versions[0].manifest_hash == "mh-async"
        assert data.versions[0].published_at == 1766400000000
        with pytest.raises(ValueError):
            await client.datasets.list_versions("bad/id")
