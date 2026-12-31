import httpx
import pytest

from newcoze import (
    AsyncClient,
    AsyncTokenAuth,
    ChatEventType,
    Client,
    NewcozeAPIError,
    TokenAuth,
    WorkflowEventType,
    WorkflowMode,
)

TEST_BASE_URL = "https://api.newcoze.test"

WORKFLOW_ERR_SSE = (
    "id: 1\n"
    "event: Error\n"
    'data: {"error_code":305000002,"error_message":"node boom","debug_url":"http://example.com/debug?workflow_id=11&space_id=22&execute_id=33","logid":"evt-log-1"}\n\n'
)

CHAT_ERR_SSE = (
    "event: error\n"
    'data: {"code":4000,"msg":"chat boom","debug_url":"http://example.com/chat-debug"}\n\n'
)


def test_workflow_mode_str_and_query_serialization(respx_mock):
    assert str(WorkflowMode.WORKFLOW) == "workflow"
    assert str(WorkflowMode.CHATFLOW) == "chatflow"
    assert WorkflowMode.WORKFLOW.value == "workflow"

    route = respx_mock.get("/v1/workflows").mock(
        httpx.Response(200, json={"code": 0, "msg": "", "data": {"items": [], "has_more": False}})
    )
    client = Client(auth=TokenAuth(token="sk-token"), base_url=TEST_BASE_URL)
    page = client.workflows.list(workflow_mode=WorkflowMode.WORKFLOW, page_num=1, page_size=5)
    assert page.items == []
    assert route.calls[0].request.url.params["workflow_mode"] == "workflow"


@pytest.mark.asyncio
async def test_async_workflow_mode_query_serialization(respx_mock):
    route = respx_mock.get("/v1/workflows").mock(
        httpx.Response(200, json={"code": 0, "msg": "", "data": {"items": [], "has_more": False}})
    )
    client = AsyncClient(auth=AsyncTokenAuth(token="sk-token"), base_url=TEST_BASE_URL)
    await client.workflows.list(workflow_mode=WorkflowMode.CHATFLOW)
    assert route.calls[0].request.url.params["workflow_mode"] == "chatflow"


def test_api_error_message_and_logid():
    raw = httpx.Response(403, headers={"x-log-id": "hdr-log"})
    err = NewcozeAPIError(403, "forbidden scope", raw_response=raw)
    assert err.message == "forbidden scope"
    assert err.msg == "forbidden scope"
    assert err.logid == "hdr-log"
    assert err.response is not None and err.response.logid == "hdr-log"


def test_stream_run_error_event_default_raises(respx_mock):
    respx_mock.post("/v1/workflows/stream_run").mock(
        httpx.Response(200, content=WORKFLOW_ERR_SSE, headers={"content-type": "text/event-stream", "x-log-id": "hdr-lg"})
    )
    client = Client(auth=TokenAuth(token="sk-token"), base_url=TEST_BASE_URL)
    stream = client.workflows.runs.stream(workflow_id="wf-1")
    with pytest.raises(NewcozeAPIError) as exc_info:
        list(stream)
    err = exc_info.value
    assert err.code == 305000002
    assert err.msg == "node boom"
    assert err.message == "node boom"
    assert err.logid == "evt-log-1"
    assert err.debug_url and "workflow_id=11" in err.debug_url


def test_stream_run_error_event_raise_disabled(respx_mock):
    respx_mock.post("/v1/workflows/stream_run").mock(
        httpx.Response(200, content=WORKFLOW_ERR_SSE, headers={"content-type": "text/event-stream", "x-log-id": "hdr-lg"})
    )
    client = Client(auth=TokenAuth(token="sk-token"), base_url=TEST_BASE_URL)
    stream = client.workflows.runs.stream(workflow_id="wf-1", raise_on_error=False)
    events = list(stream)
    assert len(events) == 1
    assert events[0].event == WorkflowEventType.ERROR
    assert events[0].error is not None and events[0].error.error_code == 305000002
    assert stream.logid == "hdr-lg"


def test_stream_resume_error_event(respx_mock):
    respx_mock.post("/v1/workflows/stream_resume").mock(
        httpx.Response(200, content=WORKFLOW_ERR_SSE, headers={"content-type": "text/event-stream", "x-log-id": "hdr-lg"})
    )
    client = Client(auth=TokenAuth(token="sk-token"), base_url=TEST_BASE_URL)
    with pytest.raises(NewcozeAPIError) as exc_info:
        list(client.workflows.runs.stream_resume(workflow_id="wf-1", event_id="1/2", resume_data="ok", interrupt_type=2))
    assert exc_info.value.code == 305000002

    events = list(
        client.workflows.runs.stream_resume(
            workflow_id="wf-1", event_id="1/2", resume_data="ok", interrupt_type=2, raise_on_error=False
        )
    )
    assert len(events) == 1 and events[0].event == WorkflowEventType.ERROR


@pytest.mark.asyncio
async def test_async_stream_error_event(respx_mock):
    respx_mock.post("/v1/workflows/stream_run").mock(
        httpx.Response(200, content=WORKFLOW_ERR_SSE, headers={"content-type": "text/event-stream", "x-log-id": "hdr-lg"})
    )
    client = AsyncClient(auth=AsyncTokenAuth(token="sk-token"), base_url=TEST_BASE_URL)
    with pytest.raises(NewcozeAPIError) as exc_info:
        async for _ in client.workflows.runs.stream(workflow_id="wf-1"):
            pass
    assert exc_info.value.code == 305000002
    assert exc_info.value.message == "node boom"
    assert exc_info.value.logid == "evt-log-1"

    events = [e async for e in client.workflows.runs.stream(workflow_id="wf-1", raise_on_error=False)]
    assert len(events) == 1 and events[0].error.error_code == 305000002

    respx_mock.post("/v1/workflows/stream_resume").mock(
        httpx.Response(200, content=WORKFLOW_ERR_SSE, headers={"content-type": "text/event-stream"})
    )
    with pytest.raises(NewcozeAPIError):
        async for _ in client.workflows.runs.stream_resume(
            workflow_id="wf-1", event_id="1/2", resume_data="ok", interrupt_type=2
        ):
            pass


def test_chat_stream_raise_on_error_switch(respx_mock):
    respx_mock.post("/v1/workflows/chat").mock(
        httpx.Response(200, content=CHAT_ERR_SSE, headers={"content-type": "text/event-stream", "x-log-id": "chat-lg"})
    )
    client = Client(auth=TokenAuth(token="sk-token"), base_url=TEST_BASE_URL)
    with pytest.raises(NewcozeAPIError) as exc_info:
        list(client.workflows.chat.stream(workflow_id="wf-1", message="hi"))
    assert exc_info.value.code == 4000
    assert exc_info.value.message == "chat boom"
    assert exc_info.value.logid == "chat-lg"

    evs = list(client.workflows.chat.stream(workflow_id="wf-1", message="hi", raise_on_error=False))
    assert len(evs) == 1 and evs[0].event == ChatEventType.ERROR
    assert evs[0].error is not None and evs[0].error.msg == "chat boom"


@pytest.mark.asyncio
async def test_async_chat_stream_raise_on_error_switch(respx_mock):
    respx_mock.post("/v1/workflows/chat").mock(
        httpx.Response(200, content=CHAT_ERR_SSE, headers={"content-type": "text/event-stream", "x-log-id": "chat-lg"})
    )
    client = AsyncClient(auth=AsyncTokenAuth(token="sk-token"), base_url=TEST_BASE_URL)
    with pytest.raises(NewcozeAPIError) as exc_info:
        async for _ in client.workflows.chat.stream(workflow_id="wf-1", message="hi"):
            pass
    assert exc_info.value.code == 4000

    evs = [e async for e in client.workflows.chat.stream(workflow_id="wf-1", message="hi", raise_on_error=False)]
    assert len(evs) == 1 and evs[0].error.msg == "chat boom"


@pytest.mark.parametrize("status,code,msg", [(400, 720702001, "not published"), (401, 401, "invalid key"), (403, 403, "forbidden"), (404, 404, "not found")])
def test_stream_non_2xx_json_error_envelope(respx_mock, status, code, msg):
    body = {"code": code, "msg": msg, "detail": {"logid": "body-logid"}}
    for path in ("/v1/workflows/stream_run", "/v1/workflows/stream_resume", "/v1/workflows/chat"):
        respx_mock.post(path).mock(
            httpx.Response(status, json=body, headers={"content-type": "application/json", "x-log-id": "hdr-logid"})
        )
    client = Client(auth=TokenAuth(token="sk-token"), base_url=TEST_BASE_URL)
    with pytest.raises(NewcozeAPIError) as e1:
        client.workflows.runs.stream(workflow_id="wf-1")
    assert e1.value.code == code and e1.value.message == msg and e1.value.logid == "hdr-logid"

    with pytest.raises(NewcozeAPIError) as e2:
        client.workflows.runs.stream_resume(workflow_id="wf-1", event_id="1/2", resume_data="ok", interrupt_type=2)
    assert e2.value.code == code and e2.value.message == msg

    with pytest.raises(NewcozeAPIError) as e3:
        client.workflows.chat.stream(workflow_id="wf-1", message="hi")
    assert e3.value.code == code and e3.value.message == msg


def test_stream_non_2xx_logid_from_detail_only(respx_mock):
    respx_mock.post("/v1/workflows/stream_run").mock(
        httpx.Response(403, json={"code": 4101, "msg": "scope denied", "detail": {"logid": "detail-only-log"}})
    )
    client = Client(auth=TokenAuth(token="sk-token"), base_url=TEST_BASE_URL)
    with pytest.raises(NewcozeAPIError) as exc_info:
        client.workflows.runs.stream(workflow_id="wf-1")
    assert exc_info.value.code == 4101
    assert exc_info.value.message == "scope denied"
    assert exc_info.value.logid == "detail-only-log"


@pytest.mark.asyncio
async def test_async_stream_non_2xx_json_error(respx_mock):
    respx_mock.post("/v1/workflows/stream_run").mock(
        httpx.Response(401, json={"code": 401, "msg": "token expired", "detail": {"logid": "al-1"}})
    )
    client = AsyncClient(auth=AsyncTokenAuth(token="sk-token"), base_url=TEST_BASE_URL)
    with pytest.raises(NewcozeAPIError) as exc_info:
        async for _ in client.workflows.runs.stream(workflow_id="wf-1"):
            pass
    assert exc_info.value.code == 401
    assert exc_info.value.message == "token expired"
    assert exc_info.value.logid == "al-1"


def test_retrieval_non_2xx_biz_code(respx_mock):
    respx_mock.post("/v1/datasets/retrieval").mock(
        httpx.Response(400, json={"code": 105000000, "msg": "top_k out of range", "detail": {"logid": "rk-1"}})
    )
    client = Client(auth=TokenAuth(token="sk-token"), base_url=TEST_BASE_URL)
    with pytest.raises(NewcozeAPIError) as exc_info:
        client.datasets.retrieve(knowledge_id="1000001", query="q", top_k=51)
    assert exc_info.value.code == 105000000
    assert exc_info.value.message == "top_k out of range"
    assert exc_info.value.logid == "rk-1"
