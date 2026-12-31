from enum import Enum, IntEnum
from typing import Optional

from newcoze.model import NewcozeModel, ListResponse
from newcoze.request import Requester
from newcoze.util import remove_url_trailing_slash
from newcoze.workflows.chat import Usage


class WorkflowExecuteStatus(str, Enum):
    SUCCESS = "Success"
    RUNNING = "Running"
    FAIL = "Fail"
    INTERRUPTED = "Interrupted"

    def __str__(self) -> str:
        return self.value


class WorkflowRunMode(IntEnum):
    SYNCHRONOUS = 0
    STREAMING = 1
    ASYNCHRONOUS = 2


class WorkflowRunHistory(NewcozeModel):
    execute_id: str
    workflow_id: str = ""
    execute_status: WorkflowExecuteStatus
    run_mode: WorkflowRunMode = WorkflowRunMode.ASYNCHRONOUS
    create_time: int = 0
    update_time: int = 0
    input: str = ""
    output: str = ""
    usage: Optional[Usage] = None
    debug_url: str = ""
    error_code: str = ""
    error_message: Optional[str] = ""
    logid: str = ""


class WorkflowsRunsRunHistoriesClient(object):
    def __init__(self, base_url: str, requester: Requester):
        self._base_url = remove_url_trailing_slash(base_url)
        self._requester = requester

    def retrieve(self, *, execute_id: str, workflow_id: str, **kwargs) -> WorkflowRunHistory:
        """GET /v1/workflows/:workflow_id/run_histories/:execute_id"""
        url = f"{self._base_url}/v1/workflows/{workflow_id}/run_histories/{execute_id}"
        headers: Optional[dict] = kwargs.get("headers")
        res = self._requester.request("get", url, False, cast=ListResponse[WorkflowRunHistory], headers=headers)
        data = res.data[0]
        data._raw_response = res._raw_response
        return data


class AsyncWorkflowsRunsRunHistoriesClient(object):
    def __init__(self, base_url: str, requester: Requester):
        self._base_url = remove_url_trailing_slash(base_url)
        self._requester = requester

    async def retrieve(self, *, execute_id: str, workflow_id: str, **kwargs) -> WorkflowRunHistory:
        """GET /v1/workflows/:workflow_id/run_histories/:execute_id"""
        url = f"{self._base_url}/v1/workflows/{workflow_id}/run_histories/{execute_id}"
        headers: Optional[dict] = kwargs.get("headers")
        res = await self._requester.arequest("get", url, False, cast=ListResponse[WorkflowRunHistory], headers=headers)
        data = res.data[0]
        data._raw_response = res._raw_response
        return data
