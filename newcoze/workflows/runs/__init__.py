from enum import Enum
from typing import TYPE_CHECKING, Any, AsyncIterator, Dict, Optional

import httpx

from newcoze.model import AsyncIteratorHTTPResponse, AsyncStream, NewcozeModel, IteratorHTTPResponse, Stream
from newcoze.request import Requester
from newcoze.util import remove_none_values, remove_url_trailing_slash
from newcoze.workflows.chat import Usage

if TYPE_CHECKING:
    from newcoze.workflows.runs.run_histories import (
        AsyncWorkflowsRunsRunHistoriesClient,
        WorkflowsRunsRunHistoriesClient,
    )


class InterruptData(NewcozeModel):
    event_id: str
    type: int
    data: Optional[str] = None
    required_parameters: Optional[Dict[str, Any]] = None


class WorkflowRunResult(NewcozeModel):
    debug_url: str = ""
    data: Optional[str] = ""
    execute_id: Optional[str] = ""
    usage: Optional[Usage] = None
    interrupt_data: Optional[InterruptData] = None


class WorkflowEventType(str, Enum):
    MESSAGE = "Message"
    ERROR = "Error"
    DONE = "Done"
    INTERRUPT = "Interrupt"
    UNKNOWN = "unknown"


class WorkflowEventMessage(NewcozeModel):
    content: str = ""
    content_type: str = "text"
    node_id: Optional[str] = None
    node_title: str = ""
    node_type: Optional[str] = None
    node_seq_id: str = ""
    node_is_finish: bool = False
    usage: Optional[Usage] = None


class WorkflowEventInterrupt(NewcozeModel):
    interrupt_data: InterruptData
    node_title: Optional[str] = None


class WorkflowEventError(NewcozeModel):
    error_code: int = 0
    error_message: str = ""
    debug_url: Optional[str] = None


class WorkflowEvent(NewcozeModel):
    id: int
    event: WorkflowEventType
    message: Optional[WorkflowEventMessage] = None
    interrupt: Optional[WorkflowEventInterrupt] = None
    error: Optional[WorkflowEventError] = None
    unknown: Optional[Dict] = None


def _workflow_stream_handler(data: Dict[str, str], raw_response: httpx.Response) -> Optional[WorkflowEvent]:
    event_id = int(data["id"]) if data.get("id", "").isdigit() else 0
    event = data["event"]
    event_data = data["data"]
    if event == WorkflowEventType.DONE:
        return None
    elif event == WorkflowEventType.MESSAGE:
        return WorkflowEvent(
            id=event_id,
            event=WorkflowEventType.MESSAGE,
            message=WorkflowEventMessage.model_validate_json(event_data),
        )
    elif event == WorkflowEventType.ERROR:
        return WorkflowEvent(
            id=event_id,
            event=WorkflowEventType.ERROR,
            error=WorkflowEventError.model_validate_json(event_data),
        )
    elif event == WorkflowEventType.INTERRUPT:
        return WorkflowEvent(
            id=event_id,
            event=WorkflowEventType.INTERRUPT,
            interrupt=WorkflowEventInterrupt.model_validate_json(event_data),
        )
    else:
        return WorkflowEvent(id=event_id, event=WorkflowEventType.UNKNOWN, unknown=data)


class WorkflowsRunsClient(object):
    def __init__(self, base_url: str, requester: Requester):
        self._base_url = remove_url_trailing_slash(base_url)
        self._requester = requester
        self._run_histories: Optional[WorkflowsRunsRunHistoriesClient] = None

    @property
    def run_histories(self) -> "WorkflowsRunsRunHistoriesClient":
        if not self._run_histories:
            from .run_histories import WorkflowsRunsRunHistoriesClient

            self._run_histories = WorkflowsRunsRunHistoriesClient(base_url=self._base_url, requester=self._requester)
        return self._run_histories

    def create(
        self,
        *,
        workflow_id: str,
        parameters: Optional[Dict[str, Any]] = None,
        is_async: bool = False,
        workflow_version: Optional[str] = None,
        **kwargs,
    ) -> WorkflowRunResult:
        """POST /v1/workflows/run"""
        url = f"{self._base_url}/v1/workflows/run"
        headers: Optional[dict] = kwargs.get("headers")
        body = remove_none_values(
            {
                "workflow_id": workflow_id,
                "parameters": parameters,
                "is_async": is_async,
                "workflow_version": workflow_version,
            }
        )
        return self._requester.request("post", url, False, cast=WorkflowRunResult, headers=headers, body=body)

    def stream(
        self,
        *,
        workflow_id: str,
        parameters: Optional[Dict[str, Any]] = None,
        workflow_version: Optional[str] = None,
        **kwargs,
    ) -> Stream[WorkflowEvent]:
        """POST /v1/workflows/stream_run"""
        url = f"{self._base_url}/v1/workflows/stream_run"
        headers: Optional[dict] = kwargs.get("headers")
        body = remove_none_values(
            {
                "workflow_id": workflow_id,
                "parameters": parameters,
                "workflow_version": workflow_version,
            }
        )
        response: IteratorHTTPResponse[str] = self._requester.request(
            "post", url, True, cast=None, headers=headers, body=body
        )
        return Stream(
            response._raw_response,
            response.data,
            fields=["id", "event", "data"],
            handler=_workflow_stream_handler,
        )

    def resume(
        self,
        *,
        workflow_id: str,
        event_id: str,
        resume_data: str,
        interrupt_type: int,
        **kwargs,
    ) -> WorkflowRunResult:
        """POST /v1/workflows/resume (non-streaming)"""
        url = f"{self._base_url}/v1/workflows/resume"
        headers: Optional[dict] = kwargs.get("headers")
        body = {
            "workflow_id": workflow_id,
            "event_id": event_id,
            "resume_data": resume_data,
            "interrupt_type": interrupt_type,
        }
        return self._requester.request("post", url, False, cast=WorkflowRunResult, headers=headers, body=body)

    def stream_resume(
        self,
        *,
        workflow_id: str,
        event_id: str,
        resume_data: str,
        interrupt_type: int,
        **kwargs,
    ) -> Stream[WorkflowEvent]:
        """POST /v1/workflows/stream_resume (SSE)"""
        url = f"{self._base_url}/v1/workflows/stream_resume"
        headers: Optional[dict] = kwargs.get("headers")
        body = {
            "workflow_id": workflow_id,
            "event_id": event_id,
            "resume_data": resume_data,
            "interrupt_type": interrupt_type,
        }
        response: IteratorHTTPResponse[str] = self._requester.request(
            "post", url, True, cast=None, headers=headers, body=body
        )
        return Stream(
            response._raw_response,
            response.data,
            fields=["id", "event", "data"],
            handler=_workflow_stream_handler,
        )


class AsyncWorkflowsRunsClient(object):
    def __init__(self, base_url: str, requester: Requester):
        self._base_url = remove_url_trailing_slash(base_url)
        self._requester = requester
        self._run_histories: Optional[AsyncWorkflowsRunsRunHistoriesClient] = None

    @property
    def run_histories(self) -> "AsyncWorkflowsRunsRunHistoriesClient":
        if not self._run_histories:
            from .run_histories import AsyncWorkflowsRunsRunHistoriesClient

            self._run_histories = AsyncWorkflowsRunsRunHistoriesClient(
                base_url=self._base_url, requester=self._requester
            )
        return self._run_histories

    async def create(
        self,
        *,
        workflow_id: str,
        parameters: Optional[Dict[str, Any]] = None,
        is_async: bool = False,
        workflow_version: Optional[str] = None,
        **kwargs,
    ) -> WorkflowRunResult:
        """POST /v1/workflows/run"""
        url = f"{self._base_url}/v1/workflows/run"
        headers: Optional[dict] = kwargs.get("headers")
        body = remove_none_values(
            {
                "workflow_id": workflow_id,
                "parameters": parameters,
                "is_async": is_async,
                "workflow_version": workflow_version,
            }
        )
        return await self._requester.arequest("post", url, False, cast=WorkflowRunResult, headers=headers, body=body)

    async def stream(
        self,
        *,
        workflow_id: str,
        parameters: Optional[Dict[str, Any]] = None,
        workflow_version: Optional[str] = None,
        **kwargs,
    ) -> AsyncIterator[WorkflowEvent]:
        """POST /v1/workflows/stream_run"""
        url = f"{self._base_url}/v1/workflows/stream_run"
        headers: Optional[dict] = kwargs.get("headers")
        body = remove_none_values(
            {
                "workflow_id": workflow_id,
                "parameters": parameters,
                "workflow_version": workflow_version,
            }
        )
        resp: AsyncIteratorHTTPResponse[str] = await self._requester.arequest(
            "post", url, True, cast=None, headers=headers, body=body
        )
        async for item in AsyncStream(
            resp.data,
            fields=["id", "event", "data"],
            handler=_workflow_stream_handler,
            raw_response=resp._raw_response,
        ):
            yield item

    async def resume(
        self,
        *,
        workflow_id: str,
        event_id: str,
        resume_data: str,
        interrupt_type: int,
        **kwargs,
    ) -> WorkflowRunResult:
        """POST /v1/workflows/resume (non-streaming)"""
        url = f"{self._base_url}/v1/workflows/resume"
        headers: Optional[dict] = kwargs.get("headers")
        body = {
            "workflow_id": workflow_id,
            "event_id": event_id,
            "resume_data": resume_data,
            "interrupt_type": interrupt_type,
        }
        return await self._requester.arequest("post", url, False, cast=WorkflowRunResult, headers=headers, body=body)

    async def stream_resume(
        self,
        *,
        workflow_id: str,
        event_id: str,
        resume_data: str,
        interrupt_type: int,
        **kwargs,
    ) -> AsyncIterator[WorkflowEvent]:
        """POST /v1/workflows/stream_resume (SSE)"""
        url = f"{self._base_url}/v1/workflows/stream_resume"
        headers: Optional[dict] = kwargs.get("headers")
        body = {
            "workflow_id": workflow_id,
            "event_id": event_id,
            "resume_data": resume_data,
            "interrupt_type": interrupt_type,
        }
        resp: AsyncIteratorHTTPResponse[str] = await self._requester.arequest(
            "post", url, True, cast=None, headers=headers, body=body
        )
        async for item in AsyncStream(
            resp.data,
            fields=["id", "event", "data"],
            handler=_workflow_stream_handler,
            raw_response=resp._raw_response,
        ):
            yield item
