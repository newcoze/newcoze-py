import httpx
import pytest

from newcoze import AsyncClient, AsyncTokenAuth, Client, TokenAuth, WorkflowEventType


TEST_BASE_URL = "https://api.newcoze.test"


class TestWorkflowsRuns:
    def test_create_and_resume(self, respx_mock):
        client = Client(auth=TokenAuth(token="ncz_token"), base_url=TEST_BASE_URL)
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

        res = client.workflows.runs.create(workflow_id="wf-1", parameters={"q": "hi"})
        assert res.execute_id == "exec-1"
        assert res.usage is not None and res.usage.token_count == 30

        resumed = client.workflows.runs.resume(
            workflow_id="wf-1", event_id="exec-1/ev-1", resume_data="yes", interrupt_type=2
        )
        assert resumed.execute_id == "exec-2"

    def test_create_with_interrupt_data(self, respx_mock):
        client = Client(auth=TokenAuth(token="ncz_token"), base_url=TEST_BASE_URL)
        respx_mock.post("/v1/workflows/run").mock(
            httpx.Response(
                200,
                json={
                    "code": 0,
                    "msg": "",
                    "execute_id": "exec-3",
                    "data": "",
                    "debug_url": "https://example.com/debug",
                    "interrupt_data": {
                        "event_id": "evt-1",
                        "type": 2,
                        "data": '{"content_type":"text"}',
                        "required_parameters": {"name": {"type": "string", "required": True}},
                    },
                },
            )
        )

        res = client.workflows.runs.create(workflow_id="wf-1")
        assert res.execute_id == "exec-3"
        assert res.interrupt_data is not None
        assert res.interrupt_data.event_id == "evt-1"
        assert res.interrupt_data.type == 2
        assert res.interrupt_data.required_parameters == {"name": {"type": "string", "required": True}}

    def test_stream_and_stream_resume(self, respx_mock):
        client = Client(auth=TokenAuth(token="ncz_token"), base_url=TEST_BASE_URL)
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

        events = list(client.workflows.runs.stream(workflow_id="wf-1"))
        assert len(events) == 1
        assert events[0].event == WorkflowEventType.MESSAGE
        assert events[0].message is not None and events[0].message.content == "hello"

        resume_events = list(
            client.workflows.runs.stream_resume(
                workflow_id="wf-1", event_id="exec-1/ev-1", resume_data="ok", interrupt_type=2
            )
        )
        assert len(resume_events) == 1

    @pytest.mark.asyncio
    async def test_async_create(self, respx_mock):
        client = AsyncClient(auth=AsyncTokenAuth(token="ncz_token"), base_url=TEST_BASE_URL)
        respx_mock.post("/v1/workflows/run").mock(
            httpx.Response(200, json={"code": 0, "msg": "", "execute_id": "exec-9", "data": "{}"})
        )
        res = await client.workflows.runs.create(workflow_id="wf-1")
        assert res.execute_id == "exec-9"
