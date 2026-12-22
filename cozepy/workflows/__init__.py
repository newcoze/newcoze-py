from typing import TYPE_CHECKING, Any, Dict, List, Optional

from cozepy.model import AsyncNumberPaged, CozeModel, DynamicStrEnum, HTTPRequest, NumberPaged, NumberPagedResponse
from cozepy.request import Requester
from cozepy.util import remove_none_values, remove_url_trailing_slash

if TYPE_CHECKING:
    from cozepy.workflows.chat import AsyncWorkflowsChatClient, WorkflowsChatClient
    from cozepy.workflows.runs import AsyncWorkflowsRunsClient, WorkflowsRunsClient


class WorkflowMode(DynamicStrEnum):
    WORKFLOW = "workflow"
    CHATFLOW = "chatflow"


class PublishStatus(DynamicStrEnum):
    ALL = "all"
    PUBLISHED_ONLINE = "published_online"
    UNPUBLISHED_DRAFT = "unpublished_draft"


class WorkflowBasic(CozeModel):
    workflow_id: str
    workflow_name: str
    workflow_mode: WorkflowMode = WorkflowMode.WORKFLOW
    description: str = ""
    icon_url: str = ""
    latest_version: str = ""
    created_at: Optional[int] = None
    updated_at: Optional[int] = None


class ParameterSchema(CozeModel):
    type: str
    required: bool = False
    description: Optional[str] = None
    default_value: Optional[Any] = None
    properties: Optional[Dict[str, "ParameterSchema"]] = None
    items: Optional["ParameterSchema"] = None


ParameterSchema.model_rebuild()


class WorkflowInputSchema(CozeModel):
    parameters: Dict[str, ParameterSchema] = {}


class WorkflowOutputSchema(CozeModel):
    terminate_plan: str = ""
    parameters: Optional[Dict[str, ParameterSchema]] = None
    content: Optional[str] = None


class WorkflowInfo(CozeModel):
    workflow_detail: WorkflowBasic
    input: Optional[WorkflowInputSchema] = None
    output: Optional[WorkflowOutputSchema] = None
    chat_flow_role: Optional[Dict[str, Any]] = None


class _PrivateListWorkflowData(CozeModel, NumberPagedResponse[WorkflowBasic]):
    items: List[WorkflowBasic]
    has_more: bool

    def get_total(self) -> Optional[int]:
        return None

    def get_has_more(self) -> Optional[bool]:
        return self.has_more

    def get_items(self) -> List[WorkflowBasic]:
        return self.items


class WorkflowsClient(object):
    def __init__(self, base_url: str, requester: Requester):
        self._base_url = remove_url_trailing_slash(base_url)
        self._requester = requester
        self._chat: Optional[WorkflowsChatClient] = None
        self._runs: Optional[WorkflowsRunsClient] = None

    @property
    def chat(self) -> "WorkflowsChatClient":
        if not self._chat:
            from .chat import WorkflowsChatClient

            self._chat = WorkflowsChatClient(base_url=self._base_url, requester=self._requester)
        return self._chat

    @property
    def runs(self) -> "WorkflowsRunsClient":
        if not self._runs:
            from .runs import WorkflowsRunsClient

            self._runs = WorkflowsRunsClient(base_url=self._base_url, requester=self._requester)
        return self._runs

    def retrieve(
        self,
        *,
        workflow_id: str,
        include_input_output: Optional[bool] = None,
        is_debug: Optional[bool] = None,
        **kwargs,
    ) -> WorkflowInfo:
        """GET /v1/workflows/:workflow_id"""
        url = f"{self._base_url}/v1/workflows/{workflow_id}"
        headers: Optional[dict] = kwargs.get("headers")
        params = remove_none_values(
            {
                "include_input_output": include_input_output,
                "is_debug": is_debug,
            }
        )
        return self._requester.request("get", url, False, WorkflowInfo, params=params, headers=headers)

    def list(
        self,
        *,
        workflow_mode: Optional[WorkflowMode] = None,
        publish_status: Optional[PublishStatus] = None,
        page_num: int = 1,
        page_size: int = 20,
        **kwargs,
    ) -> NumberPaged[WorkflowBasic]:
        """GET /v1/workflows"""
        url = f"{self._base_url}/v1/workflows"
        headers: Optional[dict] = kwargs.get("headers")

        def request_maker(i_page_num: int, i_page_size: int) -> HTTPRequest:
            return self._requester.make_request(
                "GET",
                url,
                params=remove_none_values(
                    {
                        "workflow_mode": workflow_mode,
                        "publish_status": publish_status,
                        "page_num": i_page_num,
                        "page_size": i_page_size,
                    }
                ),
                headers=headers,
                cast=_PrivateListWorkflowData,
                stream=False,
            )

        return NumberPaged(
            page_num=page_num,
            page_size=page_size,
            requestor=self._requester,
            request_maker=request_maker,
        )


class AsyncWorkflowsClient(object):
    def __init__(self, base_url: str, requester: Requester):
        self._base_url = remove_url_trailing_slash(base_url)
        self._requester = requester
        self._chat: Optional[AsyncWorkflowsChatClient] = None
        self._runs: Optional[AsyncWorkflowsRunsClient] = None

    @property
    def chat(self) -> "AsyncWorkflowsChatClient":
        if not self._chat:
            from .chat import AsyncWorkflowsChatClient

            self._chat = AsyncWorkflowsChatClient(base_url=self._base_url, requester=self._requester)
        return self._chat

    @property
    def runs(self) -> "AsyncWorkflowsRunsClient":
        if not self._runs:
            from .runs import AsyncWorkflowsRunsClient

            self._runs = AsyncWorkflowsRunsClient(base_url=self._base_url, requester=self._requester)
        return self._runs

    async def retrieve(
        self,
        *,
        workflow_id: str,
        include_input_output: Optional[bool] = None,
        is_debug: Optional[bool] = None,
        **kwargs,
    ) -> WorkflowInfo:
        """GET /v1/workflows/:workflow_id"""
        url = f"{self._base_url}/v1/workflows/{workflow_id}"
        headers: Optional[dict] = kwargs.get("headers")
        params = remove_none_values(
            {
                "include_input_output": include_input_output,
                "is_debug": is_debug,
            }
        )
        return await self._requester.arequest("get", url, False, WorkflowInfo, params=params, headers=headers)

    async def list(
        self,
        *,
        workflow_mode: Optional[WorkflowMode] = None,
        publish_status: Optional[PublishStatus] = None,
        page_num: int = 1,
        page_size: int = 20,
        **kwargs,
    ) -> AsyncNumberPaged[WorkflowBasic]:
        """GET /v1/workflows"""
        url = f"{self._base_url}/v1/workflows"
        headers: Optional[dict] = kwargs.get("headers")

        async def request_maker(i_page_num: int, i_page_size: int) -> HTTPRequest:
            return await self._requester.amake_request(
                "GET",
                url,
                params=remove_none_values(
                    {
                        "workflow_mode": workflow_mode,
                        "publish_status": publish_status,
                        "page_num": i_page_num,
                        "page_size": i_page_size,
                    }
                ),
                headers=headers,
                cast=_PrivateListWorkflowData,
                stream=False,
            )

        return await AsyncNumberPaged.build(
            page_num=page_num,
            page_size=page_size,
            requestor=self._requester,
            request_maker=request_maker,
        )
