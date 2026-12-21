from typing import Any, AsyncIterator, Dict, List, Optional

import httpx

from cozepy.conversations.message import Message
from cozepy.model import AsyncIteratorHTTPResponse, AsyncStream, CozeModel, DynamicStrEnum, IteratorHTTPResponse, Stream
from cozepy.request import Requester
from cozepy.util import remove_none_values, remove_url_trailing_slash


class InsertedMessage(CozeModel):
    id: str  # Inserted message id


class ChatStatus(DynamicStrEnum):
    """
    The running status of the session
    """

    UNKNOWN = ""
    # The session has been created.
    CREATED = "created"
    # Processing is in progress.
    IN_PROGRESS = "in_progress"
    # Processing has finished and the session has ended.
    COMPLETED = "completed"
    # The session has failed.
    FAILED = "failed"
    # The session is interrupted and requires further processing.
    REQUIRES_ACTION = "requires_action"
    # The session is canceled.
    CANCELED = "canceled"


class ChatError(CozeModel):
    # The error code. An integer type. 0 indicates success, other values indicate failure.
    code: int = 0
    # The error message. A string type.
    msg: str = ""


class ChatRequiredActionType(DynamicStrEnum):
    UNKNOWN = ""
    SUBMIT_TOOL_OUTPUTS = "submit_tool_outputs"


class ChatToolCallType(DynamicStrEnum):
    FUNCTION = "function"
    REPLY_MESSAGE = "reply_message"


class ChatToolCallFunction(CozeModel):
    # The name of the method.
    name: str
    # The parameters of the method.
    arguments: str


class ChatToolCall(CozeModel):
    # The ID for reporting the running results.
    id: str
    # The type of tool, with the enum value of function.
    type: ChatToolCallType
    # The definition of the execution method function.
    function: Optional[ChatToolCallFunction] = None


class ChatSubmitToolOutputs(CozeModel):
    # Details of the specific reported information.
    tool_calls: List[ChatToolCall]


class ChatRequiredAction(CozeModel):
    """Details of the information needed for execution."""

    # The type of additional operation, with the enum value of submit_tool_outputs.
    type: ChatRequiredActionType
    # Details of the results that need to be submitted.
    submit_tool_outputs: Optional[ChatSubmitToolOutputs] = None


class ChatUsage(CozeModel):
    # The total number of Tokens consumed, including both input and output parts.
    token_count: int = 0
    # The total number of Tokens consumed for the output part.
    output_count: int = 0
    # The total number of Tokens consumed for the input part.
    input_count: int = 0


class Chat(CozeModel):
    # The ID of the chat.
    id: str
    # The ID of the conversation.
    conversation_id: str
    # Indicates the create time of the chat. The value format is Unix timestamp in seconds.
    created_at: Optional[int] = None
    # Indicates the end time of the chat. The value format is Unix timestamp in seconds.
    completed_at: Optional[int] = None
    # Indicates the failure time of the chat. The value format is Unix timestamp in seconds.
    failed_at: Optional[int] = None
    # Additional information when creating a message.
    meta_data: Optional[Dict[str, str]] = None
    # Detailed error information when an exception occurs.
    last_error: Optional[ChatError] = None
    # The running status of the session.
    status: ChatStatus = ChatStatus.UNKNOWN
    # Details of the information needed for execution.
    required_action: Optional[ChatRequiredAction] = None
    # Detailed information about Token consumption.
    usage: Optional[ChatUsage] = None
    inserted_additional_messages: Optional[List[InsertedMessage]] = None


class ChatEventType(DynamicStrEnum):
    # Event for creating a conversation, indicating the start of the conversation.
    # 创建对话的事件，表示对话开始。
    CONVERSATION_CHAT_CREATED = "conversation.chat.created"
    # The server is processing the conversation.
    # 服务端正在处理对话。
    CONVERSATION_CHAT_IN_PROGRESS = "conversation.chat.in_progress"
    # Incremental message, usually an incremental message when type=answer.
    # 增量消息，通常是 type=answer 时的增量消息。
    CONVERSATION_MESSAGE_DELTA = "conversation.message.delta"
    # The message has been completely replied to.
    # message 已回复完成。
    CONVERSATION_MESSAGE_COMPLETED = "conversation.message.completed"
    # The conversation is completed.
    # 对话完成。
    CONVERSATION_CHAT_COMPLETED = "conversation.chat.completed"
    # This event is used to mark a failed conversation.
    # 此事件用于标识对话失败。
    CONVERSATION_CHAT_FAILED = "conversation.chat.failed"
    # The conversation is interrupted and requires the user to report the execution results of the tool.
    # 对话中断，需要使用方上报工具的执行结果。
    CONVERSATION_CHAT_REQUIRES_ACTION = "conversation.chat.requires_action"
    # PCM audio delta event.
    # 音频增量事件。
    CONVERSATION_AUDIO_DELTA = "conversation.audio.delta"
    # Error events during the streaming response process.
    # 流式响应过程中的错误事件。
    ERROR = "error"
    # The streaming response for this session ended normally.
    # 本次会话的流式返回正常结束。
    DONE = "done"
    UNKNOWN = "unknown"  # 默认的未知值


class ChatEvent(CozeModel):
    event: ChatEventType
    chat: Optional[Chat] = None
    message: Optional[Message] = None
    unknown: Optional[Dict] = None


def _chat_stream_handler(data: Dict, raw_response: httpx.Response) -> Optional[ChatEvent]:
    event = data["event"]
    event_data = data["data"]  # type: str
    if event == ChatEventType.DONE:
        return None
    elif event == ChatEventType.ERROR:
        raise Exception(f"error event: {event_data}")  # TODO: error struct format
    elif event in [
        ChatEventType.CONVERSATION_MESSAGE_DELTA,
        ChatEventType.CONVERSATION_MESSAGE_COMPLETED,
        ChatEventType.CONVERSATION_AUDIO_DELTA,
    ]:
        event = ChatEvent(event=event, message=Message.model_validate_json(event_data))
        event._raw_response = raw_response
        return event
    elif event in [
        ChatEventType.CONVERSATION_CHAT_CREATED,
        ChatEventType.CONVERSATION_CHAT_IN_PROGRESS,
        ChatEventType.CONVERSATION_CHAT_COMPLETED,
        ChatEventType.CONVERSATION_CHAT_FAILED,
        ChatEventType.CONVERSATION_CHAT_REQUIRES_ACTION,
    ]:
        event = ChatEvent(event=event, chat=Chat.model_validate_json(event_data))
        event._raw_response = raw_response
        return event
    else:
        event = ChatEvent(event=ChatEventType.UNKNOWN, unknown=data)
        event._raw_response = raw_response
        return event


class WorkflowsChatClient(object):
    def __init__(self, base_url: str, requester: Requester):
        self._base_url = remove_url_trailing_slash(base_url)
        self._requester = requester

    def stream(
        self,
        *,
        workflow_id: str,
        additional_messages: Optional[List[Message]] = None,
        parameters: Optional[Dict[str, Any]] = None,
        conversation_id: Optional[str] = None,
        ext: Optional[Dict[str, str]] = None,
        **kwargs,
    ) -> Stream[ChatEvent]:
        """
        执行对话流

        使用 Space 绑定的 API Key 和 `workflow_id` 执行已发布的对话流（流式响应）。

        :param workflow_id: required 待执行的对话流 ID，此对话流应已发布
        :param additional_messages: 对话中用户问题和历史消息
        :param parameters: 设置对话流输入参数中的自定义参数 (map[String]any)
        :param conversation_id: 对话流对应的会话 ID
        :param ext: 用于指定一些额外的字段
        """
        return self._create(
            workflow_id=workflow_id,
            additional_messages=additional_messages,
            parameters=parameters,
            conversation_id=conversation_id,
            ext=ext,
            **kwargs,
        )

    def _create(
        self,
        *,
        workflow_id: str,
        additional_messages: Optional[List[Message]] = None,
        parameters: Optional[Dict[str, Any]] = None,
        conversation_id: Optional[str] = None,
        ext: Optional[Dict[str, str]] = None,
        **kwargs,
    ) -> Stream[ChatEvent]:
        """
        执行对话流

        :param workflow_id: required 待执行的对话流 ID，此对话流应已发布
        :param additional_messages: 对话中用户问题和历史消息
        :param parameters: 设置对话流输入参数中的自定义参数 (map[String]any)
        :param conversation_id: 对话流对应的会话 ID
        :param ext: 用于指定一些额外的字段
        """
        url = f"{self._base_url}/v1/workflows/chat"
        headers: Optional[dict] = kwargs.get("headers")
        body = remove_none_values(
            {
                "workflow_id": workflow_id,
                "additional_messages": [i.model_dump() for i in additional_messages] if additional_messages else [],
                "parameters": parameters,
                "conversation_id": conversation_id,
                "ext": ext,
            }
        )
        response: IteratorHTTPResponse[str] = self._requester.request(
            "post", url, True, cast=None, headers=headers, body=body
        )
        return Stream(
            response._raw_response,
            response.data,
            fields=["event", "data"],
            handler=_chat_stream_handler,
        )


class AsyncWorkflowsChatClient(object):
    def __init__(self, base_url: str, requester: Requester):
        self._base_url = remove_url_trailing_slash(base_url)
        self._requester = requester

    async def stream(
        self,
        *,
        workflow_id: str,
        additional_messages: Optional[List[Message]] = None,
        parameters: Optional[Dict[str, Any]] = None,
        conversation_id: Optional[str] = None,
        ext: Optional[Dict[str, str]] = None,
        **kwargs,
    ) -> AsyncIterator[ChatEvent]:
        """
        执行对话流

        使用 Space 绑定的 API Key 和 `workflow_id` 执行已发布的对话流（流式响应）。

        :param workflow_id: required 待执行的对话流 ID，此对话流应已发布
        :param additional_messages: 对话中用户问题和历史消息
        :param parameters: 设置对话流输入参数中的自定义参数 (map[String]any)
        :param conversation_id: 对话流对应的会话 ID
        :param ext: 用于指定一些额外的字段
        """
        async for item in await self._create(
            workflow_id=workflow_id,
            additional_messages=additional_messages,
            parameters=parameters,
            conversation_id=conversation_id,
            ext=ext,
            **kwargs,
        ):
            yield item

    async def _create(
        self,
        *,
        workflow_id: str,
        additional_messages: Optional[List[Message]] = None,
        parameters: Optional[Dict[str, Any]] = None,
        conversation_id: Optional[str] = None,
        ext: Optional[Dict[str, str]] = None,
        **kwargs,
    ) -> AsyncIterator[ChatEvent]:
        """
        执行对话流

        :param workflow_id: required 待执行的对话流 ID，此对话流应已发布
        :param additional_messages: 对话中用户问题和历史消息
        :param parameters: 设置对话流输入参数中的自定义参数 (map[String]any)
        :param conversation_id: 对话流对应的会话 ID
        :param ext: 用于指定一些额外的字段
        """
        url = f"{self._base_url}/v1/workflows/chat"
        headers: Optional[dict] = kwargs.get("headers")
        body = remove_none_values(
            {
                "workflow_id": workflow_id,
                "additional_messages": [i.model_dump() for i in additional_messages] if additional_messages else [],
                "parameters": parameters,
                "conversation_id": conversation_id,
                "ext": ext,
            }
        )
        resp: AsyncIteratorHTTPResponse[str] = await self._requester.arequest(
            "post", url, True, cast=None, headers=headers, body=body
        )
        return AsyncStream(
            resp.data,
            fields=["event", "data"],
            handler=_chat_stream_handler,
            raw_response=resp._raw_response,
        )
