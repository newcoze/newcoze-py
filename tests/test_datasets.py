import httpx
import pytest

from newcoze import AsyncClient, AsyncTokenAuth, Client, DatasetFormatType, SearchType, TokenAuth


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
                                "dataset_id": "ds-1",
                                "name": "FAQ",
                                "format_type": 0,
                                "status": 1,
                                "doc_count": 5,
                                "slice_count": 100,
                            }
                        ],
                    },
                },
            )
        )
        respx_mock.post("/v1/datasets/retrieve").mock(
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
                                "dataset_id": "ds-1",
                                "content": "answer chunk",
                                "score": 0.9,
                                "extra": {},
                            }
                        ]
                    },
                },
            )
        )

        page = client.datasets.list(name="FAQ", format_type=DatasetFormatType.TEXT)
        assert page.total == 1
        assert page.items[0].dataset_id == "ds-1"

        res = client.datasets.retrieve(
            dataset_ids=["ds-1"], query="how to start", search_type=SearchType.HYBRID, top_k=5
        )
        assert len(res.chunks) == 1
        assert res.chunks[0].slice_id == "s-1"

    @pytest.mark.asyncio
    async def test_async_retrieve(self, respx_mock):
        client = AsyncClient(auth=AsyncTokenAuth(token="ncz_token"), base_url=TEST_BASE_URL)
        respx_mock.post("/v1/datasets/retrieve").mock(
            httpx.Response(200, json={"code": 0, "msg": "", "data": {"chunks": []}})
        )
        res = await client.datasets.retrieve(dataset_ids=["ds-1"], query="q")
        assert res.chunks == []
