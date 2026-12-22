import httpx
import pytest

from cozepy import AsyncCoze, AsyncTokenAuth, ChatEventType, ChatInputMessage, Coze, TokenAuth


class TestWorkflowsChat:
    def test_stream_and_clear(self, respx_mock):
        coze = Coze(auth=TokenAuth(token="ncz_token"))
        sse = (
            "id: 1\n"
            "event: conversation.chat.created\n"
            'data: {"id":"c1","conversation_id":"conv-1","workflow_id":"wf-1","section_id":"s1","status":"created"}\n\n'
            "id: 2\n"
            "event: conversation.message.delta\n"
            'data: {"id":"m1","chat_id":"c1","conversation_id":"conv-1","workflow_id":"wf-1","role":"assistant","type":"answer","content":"Hi","content_type":"text"}\n\n'
            "id: 3\n"
            "event: done\n"
            'data: {"debug_url":"https://example.com/debug"}\n\n'
        )
        respx_mock.post("/v1/workflows/chat").mock(
            httpx.Response(200, content=sse, headers={"content-type": "text/event-stream"})
        )
        respx_mock.post("/v1/workflows/chat/clear").mock(
            httpx.Response(
                200,
                json={"code": 0, "msg": "", "data": {"id": "s2", "conversation_id": "conv-1", "workflow_id": "wf-1"}},
            )
        )

        events = list(
            coze.workflows.chat.stream(workflow_id="wf-1", message=ChatInputMessage.build_text("hello"))
        )
        assert len(events) == 2
        assert events[0].event == ChatEventType.CONVERSATION_CHAT_CREATED
        assert events[0].chat is not None and events[0].chat.conversation_id == "conv-1"
        assert events[1].message is not None and events[1].message.content == "Hi"

        cleared = coze.workflows.chat.clear(conversation_id="conv-1", workflow_id="wf-1")
        assert cleared.id == "s2"

    @pytest.mark.asyncio
    async def test_async_clear(self, respx_mock):
        coze = AsyncCoze(auth=AsyncTokenAuth(token="ncz_token"))
        respx_mock.post("/v1/workflows/chat/clear").mock(
            httpx.Response(
                200,
                json={"code": 0, "msg": "", "data": {"id": "s3", "conversation_id": "conv-1", "workflow_id": "wf-1"}},
            )
        )
        cleared = await coze.workflows.chat.clear(conversation_id="conv-1")
        assert cleared.id == "s3"
