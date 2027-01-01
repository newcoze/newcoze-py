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
    assert err.logid == "hdr-lg"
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
    assert exc_info.value.logid == "hdr-lg"

    events = [e async for e in client.workflows.runs.stream(workflow_id="wf-1", raise_on_error=False)]
    assert len(events) == 1 and events[0].error.error_code == 305000002

    respx_mock.post("/v1/workflows/stream_resume").mock(
        httpx.Response(200, content=WORKFLOW_ERR_SSE, headers={"content-type": "text/event-stream"})
    )
    with pytest.raises(NewcozeAPIError) as resume_exc:
        async for _ in client.workflows.runs.stream_resume(
            workflow_id="wf-1", event_id="1/2", resume_data="ok", interrupt_type=2
        ):
            pass
    assert resume_exc.value.logid == "evt-log-1"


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


def test_format_requests_code_msg_edge_cases(respx_mock):
    # Negative code with "message" (no "msg" key)
    respx_mock.post("/v1/workflows/run").mock(
        httpx.Response(200, json={"code": -1, "message": "negative boom"}, headers={"x-log-id": "neg-1"})
    )
    client = Client(auth=TokenAuth(token="sk-token"), base_url=TEST_BASE_URL)
    with pytest.raises(NewcozeAPIError) as exc_info:
        client.workflows.runs.create(workflow_id="wf-1")
    assert exc_info.value.code == -1
    assert exc_info.value.message == "negative boom"
    assert "code: -1" in str(exc_info.value)

    # Numeric string code without msg key
    respx_mock.post("/v1/workflows/run").mock(
        httpx.Response(200, json={"code": "4001"})
    )
    with pytest.raises(NewcozeAPIError) as exc_info2:
        client.workflows.runs.create(workflow_id="wf-1")
    assert exc_info2.value.code == 4001

    # Non-numeric string code with msg does not raise ValueError
    respx_mock.post("/v1/workflows/run").mock(
        httpx.Response(500, json={"code": "ERR_INTERNAL", "message": "server exploded"})
    )
    with pytest.raises(NewcozeAPIError) as exc_info3:
        client.workflows.runs.create(workflow_id="wf-1")
    assert exc_info3.value.code == 500
    assert exc_info3.value.message == "server exploded"

    # Non-dict JSON body (e.g. list) on non-2xx raises NewcozeAPIError cleanly
    respx_mock.post("/v1/workflows/run").mock(
        httpx.Response(502, json=["bad", "gateway"])
    )
    with pytest.raises(NewcozeAPIError) as exc_info4:
        client.workflows.runs.create(workflow_id="wf-1")
    assert exc_info4.value.code == 502

    # Non-numeric "code" on HTTP 200 must NOT be silently swallowed as success
    respx_mock.post("/v1/workflows/run").mock(
        httpx.Response(200, json={"code": "abc", "data": {}})
    )
    with pytest.raises(NewcozeAPIError) as exc_info5:
        client.workflows.runs.create(workflow_id="wf-1")
    assert exc_info5.value.code is None
    assert "invalid response code" in exc_info5.value.message

    respx_mock.post("/v1/workflows/run").mock(
        httpx.Response(200, json={"code": "", "msg": ""})
    )
    with pytest.raises(NewcozeAPIError) as exc_info6:
        client.workflows.runs.create(workflow_id="wf-1")
    assert exc_info6.value.code is None
    assert "invalid response code" in exc_info6.value.message

    respx_mock.post("/v1/workflows/run").mock(
        httpx.Response(200, json={"code": True, "data": {}})
    )
    with pytest.raises(NewcozeAPIError) as exc_info7:
        client.workflows.runs.create(workflow_id="wf-1")
    assert exc_info7.value.code is None
    assert "invalid response code" in exc_info7.value.message


@pytest.mark.asyncio
async def test_async_streams_expose_logid_and_response(respx_mock):
    wf_ok_sse = 'id: 1\nevent: Message\ndata: {"content":"hi"}\n\nid: 2\nevent: Done\ndata: {}\n\n'
    chat_ok_sse = 'event: conversation.message.delta\ndata: {"content":"yo"}\n\nevent: done\ndata: "[DONE]"\n\n'
    respx_mock.post("/v1/workflows/stream_run").mock(
        httpx.Response(200, content=wf_ok_sse, headers={"content-type": "text/event-stream", "x-log-id": "wf-async-log"})
    )
    respx_mock.post("/v1/workflows/stream_resume").mock(
        httpx.Response(200, content=wf_ok_sse, headers={"content-type": "text/event-stream", "x-log-id": "resume-async-log"})
    )
    respx_mock.post("/v1/workflows/chat").mock(
        httpx.Response(200, content=chat_ok_sse, headers={"content-type": "text/event-stream", "x-log-id": "chat-async-log"})
    )

    client = AsyncClient(auth=AsyncTokenAuth(token="sk-token"), base_url=TEST_BASE_URL)

    # Works with direct async for AND exposes .logid / .response
    wf_stream = client.workflows.runs.stream(workflow_id="wf-1")
    wf_events = [e async for e in wf_stream]
    assert len(wf_events) == 1
    assert wf_stream.logid == "wf-async-log"
    assert wf_stream.response is not None and wf_stream.response.logid == "wf-async-log"

    # Also works when awaited eagerly before iteration
    resume_stream = await client.workflows.runs.stream_resume(
        workflow_id="wf-1", event_id="1/2", resume_data="ok", interrupt_type=2
    )
    assert resume_stream.logid == "resume-async-log"
    resume_events = [e async for e in resume_stream]
    assert len(resume_events) == 1

    chat_stream = client.workflows.chat.stream(workflow_id="wf-1", message="hi")
    chat_events = [e async for e in chat_stream]
    assert len(chat_events) == 1
    assert chat_stream.logid == "chat-async-log"
    assert chat_stream.response is not None and chat_stream.response.logid == "chat-async-log"


def test_unified_sse_error_fields_and_logid_precedence(respx_mock):
    # Workflow stream error: X-Log-ID header takes precedence over body detail.logid / logid
    wf_sse = (
        "id: 1\n"
        "event: Error\n"
        'data: {"code":720702009,"message":"alt msg","detail":{"logid":"detail-lg"}}\n\n'
    )
    respx_mock.post("/v1/workflows/stream_run").mock(
        httpx.Response(200, content=wf_sse, headers={"content-type": "text/event-stream", "x-log-id": "hdr-lg"})
    )
    client = Client(auth=TokenAuth(token="sk-token"), base_url=TEST_BASE_URL)
    with pytest.raises(NewcozeAPIError) as exc_info:
        list(client.workflows.runs.stream(workflow_id="wf-1"))
    assert exc_info.value.code == 720702009
    assert exc_info.value.message == "alt msg"
    assert exc_info.value.logid == "hdr-lg"

    # Workflow stream error fallback to body detail.logid when X-Log-ID header is absent
    respx_mock.post("/v1/workflows/stream_run").mock(
        httpx.Response(200, content=wf_sse, headers={"content-type": "text/event-stream"})
    )
    with pytest.raises(NewcozeAPIError) as exc_info_fallback:
        list(client.workflows.runs.stream(workflow_id="wf-1"))
    assert exc_info_fallback.value.logid == "detail-lg"

    # Chat stream error: X-Log-ID header takes precedence over body detail.logid
    chat_sse = (
        "event: error\n"
        'data: {"error_code":305000002,"error_message":"chat node err","detail":{"logid":"chat-detail-lg"}}\n\n'
    )
    respx_mock.post("/v1/workflows/chat").mock(
        httpx.Response(200, content=chat_sse, headers={"content-type": "text/event-stream", "x-log-id": "hdr-lg"})
    )
    with pytest.raises(NewcozeAPIError) as exc_info2:
        list(client.workflows.chat.stream(workflow_id="wf-1", message="hi"))
    assert exc_info2.value.code == 305000002
    assert exc_info2.value.message == "chat node err"
    assert exc_info2.value.logid == "hdr-lg"

    # Chat stream error fallback to body detail.logid when X-Log-ID header is absent
    respx_mock.post("/v1/workflows/chat").mock(
        httpx.Response(200, content=chat_sse, headers={"content-type": "text/event-stream"})
    )
    with pytest.raises(NewcozeAPIError) as exc_info2_fallback:
        list(client.workflows.chat.stream(workflow_id="wf-1", message="hi"))
    assert exc_info2_fallback.value.logid == "chat-detail-lg"


def test_http_response_logid_optional():
    from newcoze.model import HTTPResponse

    assert HTTPResponse(None).logid is None  # type: ignore
    assert HTTPResponse(httpx.Response(200)).logid is None
    assert HTTPResponse(httpx.Response(200, headers={"x-log-id": "abc"})).logid == "abc"


@pytest.mark.asyncio
async def test_lazy_async_stream_concurrent_open_invokes_opener_once():
    import asyncio
    from newcoze.model import AsyncStream, LazyAsyncStream

    open_count = 0

    async def empty_lines():
        if False:
            yield ""

    async def opener():
        nonlocal open_count
        open_count += 1
        await asyncio.sleep(0.02)
        return AsyncStream(
            empty_lines(),
            ["event", "data"],
            lambda data, raw: None,
            httpx.Response(200, headers={"x-log-id": "concurrent-log"}),
        )

    lazy = LazyAsyncStream(opener)
    s1, s2, s3 = await asyncio.gather(lazy, lazy, lazy)
    assert open_count == 1
    assert s1 is s2 is s3
    assert lazy.logid == "concurrent-log"


def test_http_200_non_dict_and_null_body_raises_api_error(respx_mock):
    client = Client(auth=TokenAuth(token="sk-token"), base_url=TEST_BASE_URL)

    # HTTP 200 with JSON list on single-model cast raises NewcozeAPIError (not ValidationError)
    respx_mock.post("/v1/workflows/run").mock(
        httpx.Response(200, json=["unexpected", "list"], headers={"x-log-id": "list-200-lg"})
    )
    with pytest.raises(NewcozeAPIError) as exc_list:
        client.workflows.runs.create(workflow_id="wf-1")
    assert exc_list.value.code == 200
    assert exc_list.value.logid == "list-200-lg"
    assert "expected object" in exc_list.value.message

    # HTTP 200 with JSON null on single-model cast raises NewcozeAPIError
    respx_mock.post("/v1/workflows/run").mock(
        httpx.Response(200, content=b"null", headers={"content-type": "application/json", "x-log-id": "null-200-lg"})
    )
    with pytest.raises(NewcozeAPIError) as exc_null:
        client.workflows.runs.create(workflow_id="wf-1")
    assert exc_null.value.code == 200
    assert exc_null.value.logid == "null-200-lg"
    assert "null" in exc_null.value.message

    # HTTP 200 with envelope {"code": 0, "data": null} still succeeds for all-optional model
    respx_mock.post("/v1/workflows/run").mock(
        httpx.Response(200, json={"code": 0, "msg": "", "data": None})
    )
    res = client.workflows.runs.create(workflow_id="wf-1")
    assert res is not None

    # HTTP 200 with non-list data on ListResponse cast raises NewcozeAPIError
    respx_mock.get("/v1/workflows/wf-1/run_histories/exec-1").mock(
        httpx.Response(200, json={"code": 0, "msg": "", "data": {"unexpected": "dict"}}, headers={"x-log-id": "not-list-lg"})
    )
    with pytest.raises(NewcozeAPIError) as exc_not_list:
        client.workflows.runs.run_histories.retrieve(workflow_id="wf-1", execute_id="exec-1")
    assert exc_not_list.value.code == 200
    assert exc_not_list.value.logid == "not-list-lg"
    assert "expected list" in exc_not_list.value.message


@pytest.mark.asyncio
async def test_async_http_200_non_dict_and_null_body_raises_api_error(respx_mock):
    client = AsyncClient(auth=AsyncTokenAuth(token="sk-token"), base_url=TEST_BASE_URL)

    respx_mock.post("/v1/workflows/run").mock(
        httpx.Response(200, json=["unexpected", "list"], headers={"x-log-id": "alist-200-lg"})
    )
    with pytest.raises(NewcozeAPIError) as exc_list:
        await client.workflows.runs.create(workflow_id="wf-1")
    assert exc_list.value.code == 200
    assert exc_list.value.logid == "alist-200-lg"

    respx_mock.post("/v1/workflows/run").mock(
        httpx.Response(200, content=b"null", headers={"content-type": "application/json", "x-log-id": "anull-200-lg"})
    )
    with pytest.raises(NewcozeAPIError) as exc_null:
        await client.workflows.runs.create(workflow_id="wf-1")
    assert exc_null.value.code == 200
    assert exc_null.value.logid == "anull-200-lg"


def test_model_validate_validation_error_wrapped_as_api_error(respx_mock):
    from pydantic import ValidationError
    from newcoze.model import ListResponse, NewcozeModel
    from newcoze.request import Requester

    class StrictItem(NewcozeModel):
        required_id: str

    requester = Requester(auth=TokenAuth(token="sk-token"))

    # Single model missing required field
    respx_mock.get(f"{TEST_BASE_URL}/v1/strict/item").mock(
        httpx.Response(200, json={"code": 0, "msg": "", "data": {}}, headers={"x-log-id": "val-err-1"})
    )
    with pytest.raises(NewcozeAPIError) as exc_single:
        requester.request("get", f"{TEST_BASE_URL}/v1/strict/item", False, cast=StrictItem)
    assert exc_single.value.code == 200
    assert exc_single.value.logid == "val-err-1"
    assert "invalid response payload" in exc_single.value.message
    assert isinstance(exc_single.value.__cause__, ValidationError)

    # List[Model] item missing required field
    respx_mock.get(f"{TEST_BASE_URL}/v1/strict/list").mock(
        httpx.Response(200, json={"code": 0, "msg": "", "data": [{}]}, headers={"x-log-id": "val-err-2"})
    )
    with pytest.raises(NewcozeAPIError) as exc_list:
        requester.request("get", f"{TEST_BASE_URL}/v1/strict/list", False, cast=[StrictItem])
    assert exc_list.value.code == 200
    assert exc_list.value.logid == "val-err-2"
    assert "invalid response payload" in exc_list.value.message
    assert isinstance(exc_list.value.__cause__, ValidationError)

    # ListResponse[Model] item missing required field
    respx_mock.get(f"{TEST_BASE_URL}/v1/strict/list_resp").mock(
        httpx.Response(200, json={"code": 0, "msg": "", "data": [{}]}, headers={"x-log-id": "val-err-3"})
    )
    with pytest.raises(NewcozeAPIError) as exc_list_resp:
        requester.request("get", f"{TEST_BASE_URL}/v1/strict/list_resp", False, cast=ListResponse[StrictItem])
    assert exc_list_resp.value.code == 200
    assert exc_list_resp.value.logid == "val-err-3"
    assert "invalid response payload" in exc_list_resp.value.message
    assert isinstance(exc_list_resp.value.__cause__, ValidationError)


@pytest.mark.asyncio
async def test_async_model_validate_validation_error_wrapped_as_api_error(respx_mock):
    from pydantic import ValidationError
    from newcoze.model import ListResponse, NewcozeModel
    from newcoze.request import Requester

    class StrictItem(NewcozeModel):
        required_id: str

    requester = Requester(auth=AsyncTokenAuth(token="sk-token"))

    respx_mock.get(f"{TEST_BASE_URL}/v1/strict/item").mock(
        httpx.Response(200, json={"code": 0, "msg": "", "data": {}}, headers={"x-log-id": "aval-err-1"})
    )
    with pytest.raises(NewcozeAPIError) as exc_single:
        await requester.arequest("get", f"{TEST_BASE_URL}/v1/strict/item", False, cast=StrictItem)
    assert exc_single.value.code == 200
    assert exc_single.value.logid == "aval-err-1"
    assert "invalid response payload" in exc_single.value.message
    assert isinstance(exc_single.value.__cause__, ValidationError)

    respx_mock.get(f"{TEST_BASE_URL}/v1/strict/list_resp").mock(
        httpx.Response(200, json={"code": 0, "msg": "", "data": [{}]}, headers={"x-log-id": "aval-err-2"})
    )
    with pytest.raises(NewcozeAPIError) as exc_list_resp:
        await requester.arequest("get", f"{TEST_BASE_URL}/v1/strict/list_resp", False, cast=ListResponse[StrictItem])
    assert exc_list_resp.value.code == 200
    assert exc_list_resp.value.logid == "aval-err-2"
    assert "invalid response payload" in exc_list_resp.value.message
    assert isinstance(exc_list_resp.value.__cause__, ValidationError)


@pytest.mark.asyncio
async def test_lazy_async_stream_caches_open_failure():
    from newcoze.model import LazyAsyncStream

    open_count = 0

    async def failing_opener():
        nonlocal open_count
        open_count += 1
        raise NewcozeAPIError(502, "bad gateway", "fail-log-502")

    lazy = LazyAsyncStream(failing_opener)

    with pytest.raises(NewcozeAPIError) as first_exc:
        await lazy
    assert first_exc.value.code == 502
    assert open_count == 1

    with pytest.raises(NewcozeAPIError) as second_exc:
        async for _ in lazy:
            pass
    assert second_exc.value is first_exc.value
    assert open_count == 1


def test_newcoze_model_logid_property(respx_mock):
    from newcoze.model import NewcozeModel

    class SampleModel(NewcozeModel):
        value: str = ""

    # Without raw response
    bare = SampleModel(value="x")
    assert bare.logid is None

    # With raw response header
    respx_mock.post("/v1/workflows/run").mock(
        httpx.Response(
            200,
            json={"code": 0, "msg": "", "data": "{}", "debug_url": "http://example.com/d"},
            headers={"x-log-id": "model-logid-123"},
        )
    )
    client = Client(auth=TokenAuth(token="sk-token"), base_url=TEST_BASE_URL)
    res = client.workflows.runs.create(workflow_id="wf-1")
    assert res.logid == "model-logid-123"
    assert res.response.logid == "model-logid-123"
