import httpx
import pytest

from cozepy import AsyncCoze, AsyncTokenAuth, Coze, TokenAuth, WorkflowEventType


class TestWorkflowsRuns:
    def test_create_and_resume(self, respx_mock):
        coze = Coze(auth=TokenAuth(token="ncz_token"))
        respx_mock.post("/v1/workflows/run").mock(
            httpx.Response(
                200,
                json={
                    "code": 0,
                    "msg": "",
                    "execute_id": "exec-1",
                    "data": '{"output":"ok"}',
                    "debug_url": "https://example.com/debug",
                    "usage": {"input_count": 10, "output_count": 20, "token_count": 30},
                },
            )
        )
        respx_mock.post("/v1/workflows/resume").mock(
            httpx.Response(
                200,
                json={
                    "code": 0,
                    "msg": "",
                    "execute_id": "exec-2",
                    "data": '{"resumed":true}',
                    "debug_url": "https://example.com/debug",
                },
            )
        )

        res = coze.workflows.runs.create(workflow_id="wf-1", parameters={"q": "hi"})
        assert res.execute_id == "exec-1"
        assert res.usage is not None and res.usage.token_count == 30

        resumed = coze.workflows.runs.resume(
            workflow_id="wf-1", event_id="exec-1/ev-1", resume_data="yes", interrupt_type=2
        )
        assert resumed.execute_id == "exec-2"

    def test_stream_and_stream_resume(self, respx_mock):
        coze = Coze(auth=TokenAuth(token="ncz_token"))
        sse = (
            "id: 0\n"
            "event: Message\n"
            'data: {"content":"hello","content_type":"text","node_title":"End","node_seq_id":"0","node_is_finish":true}\n\n'
            "id: 1\n"
            "event: Done\n"
            'data: {"debug_url":"https://example.com/debug"}\n\n'
        )
        respx_mock.post("/v1/workflows/stream_run").mock(
            httpx.Response(200, content=sse, headers={"content-type": "text/event-stream"})
        )
        respx_mock.post("/v1/workflows/stream_resume").mock(
            httpx.Response(200, content=sse, headers={"content-type": "text/event-stream"})
        )

        events = list(coze.workflows.runs.stream(workflow_id="wf-1"))
        assert len(events) == 1
        assert events[0].event == WorkflowEventType.MESSAGE
        assert events[0].message is not None and events[0].message.content == "hello"

        resume_events = list(
            coze.workflows.runs.stream_resume(
                workflow_id="wf-1", event_id="exec-1/ev-1", resume_data="ok", interrupt_type=2
            )
        )
        assert len(resume_events) == 1

    @pytest.mark.asyncio
    async def test_async_create(self, respx_mock):
        coze = AsyncCoze(auth=AsyncTokenAuth(token="ncz_token"))
        respx_mock.post("/v1/workflows/run").mock(
            httpx.Response(200, json={"code": 0, "msg": "", "execute_id": "exec-9", "data": "{}"})
        )
        res = await coze.workflows.runs.create(workflow_id="wf-1")
        assert res.execute_id == "exec-9"
