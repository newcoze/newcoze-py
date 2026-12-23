import httpx
import pytest

from newcoze import AsyncClient, AsyncTokenAuth, Client, TokenAuth, WorkflowMode


TEST_BASE_URL = "https://api.newcoze.test"


class TestWorkflows:
    def test_list_and_retrieve(self, respx_mock):
        client = Client(auth=TokenAuth(token="ncz_token"), base_url=TEST_BASE_URL)
        respx_mock.get("/v1/workflows").mock(
            httpx.Response(
                200,
                json={
                    "code": 0,
                    "msg": "",
                    "data": {
                        "items": [
                            {
                                "workflow_id": "wf-1",
                                "workflow_name": "demo",
                                "workflow_mode": "chatflow",
                                "latest_version": "v0.0.1",
                            }
                        ],
                        "has_more": False,
                    },
                },
            )
        )
        respx_mock.get("/v1/workflows/wf-1").mock(
            httpx.Response(
                200,
                json={
                    "code": 0,
                    "msg": "",
                    "data": {
                        "workflow_detail": {
                            "workflow_id": "wf-1",
                            "workflow_name": "demo",
                            "workflow_mode": "chatflow",
                        },
                        "input": {
                            "parameters": {
                                "USER_INPUT": {"type": "string", "required": True},
                            }
                        },
                    },
                },
            )
        )

        page = client.workflows.list(workflow_mode=WorkflowMode.CHATFLOW)
        assert len(page.items) == 1
        assert page.items[0].workflow_id == "wf-1"

        info = client.workflows.retrieve(workflow_id="wf-1", include_input_output=True)
        assert info.workflow_detail.workflow_name == "demo"
        assert info.input is not None
        assert info.input.parameters["USER_INPUT"].required is True

    @pytest.mark.asyncio
    async def test_async_list_and_retrieve(self, respx_mock):
        client = AsyncClient(auth=AsyncTokenAuth(token="ncz_token"), base_url=TEST_BASE_URL)
        respx_mock.get("/v1/workflows").mock(
            httpx.Response(
                200,
                json={"code": 0, "msg": "", "data": {"items": [], "has_more": False}},
            )
        )
        page = await client.workflows.list()
        assert page.items == []
