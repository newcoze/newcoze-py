import httpx
import pytest

from cozepy import AsyncCoze, AsyncTokenAuth, Coze, TokenAuth, WorkflowExecuteStatus, WorkflowRunMode


class TestWorkflowRunHistory:
    def test_retrieve(self, respx_mock):
        coze = Coze(auth=TokenAuth(token="ncz_token"))
        respx_mock.get("/v1/workflows/wf-1/run_histories/exec-1").mock(
            httpx.Response(
                200,
                json={
                    "code": 0,
                    "msg": "",
                    "data": [
                        {
                            "execute_id": "exec-1",
                            "workflow_id": "wf-1",
                            "execute_status": "Success",
                            "run_mode": 2,
                            "output": '{"v":1}',
                        }
                    ],
                },
            )
        )
        history = coze.workflows.runs.run_histories.retrieve(workflow_id="wf-1", execute_id="exec-1")
        assert history.execute_id == "exec-1"
        assert history.execute_status == WorkflowExecuteStatus.SUCCESS
        assert history.run_mode == WorkflowRunMode.ASYNCHRONOUS

    @pytest.mark.asyncio
    async def test_async_retrieve(self, respx_mock):
        coze = AsyncCoze(auth=AsyncTokenAuth(token="ncz_token"))
        respx_mock.get("/v1/workflows/wf-1/run_histories/exec-1").mock(
            httpx.Response(
                200,
                json={
                    "code": 0,
                    "msg": "",
                    "data": [{"execute_id": "exec-1", "execute_status": "Running"}],
                },
            )
        )
        history = await coze.workflows.runs.run_histories.retrieve(workflow_id="wf-1", execute_id="exec-1")
        assert history.execute_status == WorkflowExecuteStatus.RUNNING
