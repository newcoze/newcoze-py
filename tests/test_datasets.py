import json

import httpx
import pytest

from newcoze import (
    AsyncClient,
    AsyncTokenAuth,
    Client,
    RetrievalSetting,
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
                                "source_type": 0,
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
        route = respx_mock.post("/v1/datasets/retrieval").mock(
            httpx.Response(
                200,
                json={
                    "records": [
                        {
                            "content": "answer chunk",
                            "score": 0.9,
                            "title": "guide.md",
                            "metadata": {
                                "slice_id": "s-1",
                                "document_id": "d-1",
                                "knowledge_id": "1000001",
                                "version": "v1.0.0",
                                "release_id": "8001",
                                "manifest_hash": "mh-1",
                            },
                        }
                    ],
                    "knowledge_id": "1000001",
                    "version": "v1.0.0",
                    "release_id": "8001",
                    "manifest_hash": "mh-1",
                },
            )
        )

        page = client.datasets.list(name="FAQ")
        assert page.total == 1
        assert page.items[0].dataset_id == "1000001"
        assert page.items[0].latest_version == "v1.0.2"

        res = client.datasets.retrieve(
            knowledge_id="1000001",
            version="v1.0.0",
            query="how to start",
            top_k=5,
            score_threshold=0.5,
            search_type=SearchType.SEMANTIC,
        )
        assert len(res.records) == 1
        assert res.records[0].title == "guide.md"
        assert res.records[0].content == "answer chunk"
        assert res.version == "v1.0.0"
        assert res.release_id == "8001"

        body = json.loads(route.calls[0].request.content.decode("utf-8"))
        assert body["knowledge_id"] == "1000001"
        assert body["version"] == "v1.0.0"
        assert body["retrieval_setting"] == {"top_k": 5, "score_threshold": 0.5}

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

        with pytest.raises(ValueError):
            client.datasets.retrieve(knowledge_id="", query="x")
        with pytest.raises(ValueError):
            client.datasets.retrieve(knowledge_id="1000001", version="draft", query="x")
        with pytest.raises(ValueError):
            client.datasets.list_versions("bad/id")

        r2 = respx_mock.post("/v1/datasets/retrieval").mock(
            httpx.Response(200, json={"records": [], "knowledge_id": "1000001", "version": "v1.0.0"})
        )
        out = client.datasets.retrieve(
            knowledge_id="1000001",
            query="x",
            retrieval_setting=RetrievalSetting(top_k=3),
        )
        assert out.records == []
        body2 = json.loads(r2.calls[0].request.content.decode("utf-8"))
        assert body2["knowledge_id"] == "1000001"
        assert "version" not in body2
        assert body2["retrieval_setting"] == {"top_k": 3}

    @pytest.mark.asyncio
    async def test_async_retrieve(self, respx_mock):
        client = AsyncClient(auth=AsyncTokenAuth(token="ncz_token"), base_url=TEST_BASE_URL)
        route = respx_mock.post("/v1/datasets/retrieval").mock(
            httpx.Response(200, json={"records": [], "knowledge_id": "1000001", "version": "v1.0.0"})
        )
        res = await client.datasets.retrieve(knowledge_id="1000001", query="q")
        assert res.records == []
        body = json.loads(route.calls[0].request.content.decode("utf-8"))
        assert body["knowledge_id"] == "1000001"
        with pytest.raises(ValueError):
            await client.datasets.retrieve(knowledge_id="", query="q")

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
        assert data.total_count == 1
        assert data.versions[0].manifest_hash == "mh-async"
