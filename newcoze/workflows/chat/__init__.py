import json
from functools import partial
from typing import Any, Dict, List, Optional, Tuple, Union

import httpx

from newcoze.exception import NewcozeAPIError
from newcoze.model import (
    AsyncIteratorHTTPResponse,
    AsyncStream,
    DynamicStrEnum,
    IteratorHTTPResponse,
    LazyAsyncStream,
    NewcozeModel,
    Stream,
)
from newcoze.request import Requester
from newcoze.util import remove_none_values, remove_url_trailing_slash


class MessageRole(DynamicStrEnum):
    UNKNOWN = "unknown"
    USER = "user"
    ASSISTANT = "assistant"


class MessageType(DynamicStrEnum):
    UNKNOWN = ""
    QUESTION = "question"
    ANSWER = "answer"
    FOLLOW_UP = "follow_up"


class MessageContentType(DynamicStrEnum):
    TEXT = "text"
    OBJECT_STRING = "object_string"


class MessageObjectStringType(DynamicStrEnum):
    TEXT = "text"
    FILE = "file"
    IMAGE = "image"


class MessageObjectString(NewcozeModel):
    type: MessageObjectStringType
    text: Optional[str] = None
    file_url: Optional[str] = None

    @staticmethod
    def build_text(text: str) -> "MessageObjectString":
        return MessageObjectString(type=MessageObjectStringType.TEXT, text=text)

    @staticmethod
    def build_image(file_url: str) -> "MessageObjectString":
        return MessageObjectString(type=MessageObjectStringType.IMAGE, file_url=file_url)

    @staticmethod
    def build_file(file_url: str) -> "MessageObjectString":
        return MessageObjectString(type=MessageObjectStringType.FILE, file_url=file_url)


class ChatInputMessage(NewcozeModel):
    content: str
    content_type: MessageContentType = MessageContentType.TEXT
    meta_data: Optional[Dict[str, str]] = None

    @staticmethod
    def build_text(content: str, meta_data: Optional[Dict[str, str]] = None) -> "ChatInputMessage":
        return ChatInputMessage(content=content, content_type=MessageContentType.TEXT, meta_data=meta_data)

    @staticmethod
    def build_objects(
        objects: List[MessageObjectString], meta_data: Optional[Dict[str, str]] = None
    ) -> "ChatInputMessage":
        return ChatInputMessage(
            content=json.dumps([o.model_dump(exclude_none=True) for o in objects], ensure_ascii=False),
            content_type=MessageContentType.OBJECT_STRING,
            meta_data=meta_data,
        )


class Message(NewcozeModel):
    id: str = ""
    chat_id: str = ""
    conversation_id: str = ""
    workflow_id: str = ""
    section_id: str = ""
    role: MessageRole = MessageRole.ASSISTANT
    type: MessageType = MessageType.ANSWER
    content: str = ""
    reasoning_content: Optional[str] = None
    content_type: MessageContentType = MessageContentType.TEXT
    meta_data: Optional[Dict[str, str]] = None
    created_at: Optional[int] = None
    updated_at: Optional[int] = None


class ChatStatus(DynamicStrEnum):
    UNKNOWN = ""
    CREATED = "created"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    REQUIRES_ACTION = "requires_action"
    CANCELED = "canceled"


class ChatError(NewcozeModel):
    code: int = 0
    msg: str = ""
    debug_url: Optional[str] = None
    logid: Optional[str] = None


class Usage(NewcozeModel):
    input_count: int = 0
    output_count: int = 0
    token_count: int = 0


class SuggestReplyInfo(NewcozeModel):
    suggest_reply_mode: Optional[int] = None
    customized_suggest_prompt: Optional[str] = None


class Chat(NewcozeModel):
    id: str
    conversation_id: str
    workflow_id: str = ""
    section_id: str = ""
    execute_id: Optional[str] = None
    created_at: Optional[int] = None
    completed_at: Optional[int] = None
    failed_at: Optional[int] = None
    meta_data: Optional[Dict[str, str]] = None
    last_error: Optional[ChatError] = None
    status: ChatStatus = ChatStatus.UNKNOWN
    usage: Optional[Usage] = None


class ChatEventType(DynamicStrEnum):
    CONVERSATION_CHAT_CREATED = "conversation.chat.created"
    CONVERSATION_CHAT_IN_PROGRESS = "conversation.chat.in_progress"
    CONVERSATION_MESSAGE_DELTA = "conversation.message.delta"
    CONVERSATION_MESSAGE_COMPLETED = "conversation.message.completed"
    CONVERSATION_CHAT_COMPLETED = "conversation.chat.completed"
    CONVERSATION_CHAT_FAILED = "conversation.chat.failed"
    CONVERSATION_CHAT_REQUIRES_ACTION = "conversation.chat.requires_action"
    ERROR = "error"
    DONE = "done"
    UNKNOWN = "unknown"


class ChatEvent(NewcozeModel):
    event: ChatEventType
    chat: Optional[Chat] = None
    message: Optional[Message] = None
    error: Optional[ChatError] = None
    unknown: Optional[Dict] = None


class ClearChatContextResult(NewcozeModel):
    id: str
    conversation_id: str
    workflow_id: str = ""


def _parse_int_code(raw: Any) -> Optional[int]:
    if isinstance(raw, bool):
        return None
    if isinstance(raw, int):
        return raw
    if isinstance(raw, str) and raw.strip():
        try:
            return int(raw.strip())
        except ValueError:
            return None
    return None


def _parse_chat_error_payload(
    event_data: str, raw_response: httpx.Response
) -> Tuple[Optional[int], str, Optional[str], Optional[str], Optional[Dict[str, Any]]]:
    header_logid = raw_response.headers.get("x-log-id")
    try:
        payload = json.loads(event_data)
    except (TypeError, ValueError):
        return None, event_data, header_logid, None, None
    if not isinstance(payload, dict):
        return None, event_data, header_logid, None, None
    detail = payload.get("detail")
    logid = (
        payload.get("logid")
        or (detail.get("logid") if isinstance(detail, dict) else None)
        or header_logid
    )
    raw_code = payload.get("code") if "code" in payload else payload.get("error_code")
    code = _parse_int_code(raw_code)
    raw_msg = payload.get("msg") or payload.get("error_message") or payload.get("message") or event_data
    msg = str(raw_msg) if raw_msg else event_data
    debug_url = payload.get("debug_url")
    return code, msg, logid, debug_url, payload


def _chat_error_to_api_error(event_data: str, raw_response: httpx.Response) -> NewcozeAPIError:
    """Turn a chat stream ``error`` event into a typed :class:`NewcozeAPIError`."""
    code, msg, logid, debug_url, _ = _parse_chat_error_payload(event_data, raw_response)
    return NewcozeAPIError(
        code if code is not None and code != 0 else None,
        msg,
        logid,
        debug_url,
        raw_response=raw_response,
    )


def _chat_stream_handler(data: Dict, raw_response: httpx.Response, *, raise_on_error: bool = True) -> Optional[ChatEvent]:
    event = data["event"]
    event_data = data["data"]
    if event == ChatEventType.DONE:
        return None
    elif event == ChatEventType.ERROR or str(event).lower() == "error":
        if raise_on_error:
            raise _chat_error_to_api_error(event_data, raw_response)
        code, msg, logid, debug_url, payload = _parse_chat_error_payload(event_data, raw_response)
        err = ChatError(
            code=code or 0,
            msg=msg,
            debug_url=debug_url,
            logid=logid,
        )
        ev = ChatEvent(event=ChatEventType.ERROR, error=err, unknown=payload)
        ev._raw_response = raw_response
        return ev
    elif event in [
        ChatEventType.CONVERSATION_MESSAGE_DELTA,
        ChatEventType.CONVERSATION_MESSAGE_COMPLETED,
    ]:
        ev = ChatEvent(event=event, message=Message.model_validate_json(event_data))
        ev._raw_response = raw_response
        return ev
    elif event in [
        ChatEventType.CONVERSATION_CHAT_CREATED,
        ChatEventType.CONVERSATION_CHAT_IN_PROGRESS,
        ChatEventType.CONVERSATION_CHAT_COMPLETED,
        ChatEventType.CONVERSATION_CHAT_FAILED,
        ChatEventType.CONVERSATION_CHAT_REQUIRES_ACTION,
    ]:
        ev = ChatEvent(event=event, chat=Chat.model_validate_json(event_data))
        ev._raw_response = raw_response
        return ev
    else:
        ev = ChatEvent(event=ChatEventType.UNKNOWN, unknown=data)
        ev._raw_response = raw_response
        return ev


def _normalize_message(message: Union[ChatInputMessage, str]) -> Dict[str, Any]:
    if isinstance(message, str):
        return ChatInputMessage.build_text(message).model_dump(exclude_none=True)
    return message.model_dump(exclude_none=True)


class WorkflowsChatClient(object):
    def __init__(self, base_url: str, requester: Requester):
        self._base_url = remove_url_trailing_slash(base_url)
        self._requester = requester

    def stream(
        self,
        *,
        workflow_id: str,
        message: Union[ChatInputMessage, str],
        conversation_id: Optional[str] = None,
        parameters: Optional[Dict[str, Any]] = None,
        workflow_version: Optional[str] = None,
        execute_mode: Optional[str] = None,
        suggest_reply_info: Optional[SuggestReplyInfo] = None,
        raise_on_error: bool = True,
        **kwargs,
    ) -> Stream[ChatEvent]:
        """POST /v1/workflows/chat"""
        url = f"{self._base_url}/v1/workflows/chat"
        headers: Optional[dict] = kwargs.get("headers")
        body = remove_none_values(
            {
                "workflow_id": workflow_id,
                "message": _normalize_message(message),
                "conversation_id": conversation_id,
                "parameters": parameters,
                "workflow_version": workflow_version,
                "execute_mode": execute_mode,
                "suggest_reply_info": suggest_reply_info.model_dump(exclude_none=True)
                if suggest_reply_info is not None
                else None,
            }
        )
        response: IteratorHTTPResponse[str] = self._requester.request(
            "post", url, True, cast=None, headers=headers, body=body
        )
        return Stream(
            response._raw_response,
            response.data,
            fields=["event", "data"],
            handler=partial(_chat_stream_handler, raise_on_error=raise_on_error),
        )

    def clear(
        self,
        *,
        conversation_id: str,
        workflow_id: Optional[str] = None,
        **kwargs,
    ) -> ClearChatContextResult:
        """POST /v1/workflows/chat/clear"""
        url = f"{self._base_url}/v1/workflows/chat/clear"
        headers: Optional[dict] = kwargs.get("headers")
        body = remove_none_values(
            {
                "conversation_id": conversation_id,
                "workflow_id": workflow_id,
            }
        )
        return self._requester.request("post", url, False, cast=ClearChatContextResult, headers=headers, body=body)


class AsyncWorkflowsChatClient(object):
    def __init__(self, base_url: str, requester: Requester):
        self._base_url = remove_url_trailing_slash(base_url)
        self._requester = requester

    def stream(
        self,
        *,
        workflow_id: str,
        message: Union[ChatInputMessage, str],
        conversation_id: Optional[str] = None,
        parameters: Optional[Dict[str, Any]] = None,
        workflow_version: Optional[str] = None,
        execute_mode: Optional[str] = None,
        suggest_reply_info: Optional[SuggestReplyInfo] = None,
        raise_on_error: bool = True,
        **kwargs,
    ) -> LazyAsyncStream[ChatEvent]:
        """POST /v1/workflows/chat"""
        url = f"{self._base_url}/v1/workflows/chat"
        headers: Optional[dict] = kwargs.get("headers")
        body = remove_none_values(
            {
                "workflow_id": workflow_id,
                "message": _normalize_message(message),
                "conversation_id": conversation_id,
                "parameters": parameters,
                "workflow_version": workflow_version,
                "execute_mode": execute_mode,
                "suggest_reply_info": suggest_reply_info.model_dump(exclude_none=True)
                if suggest_reply_info is not None
                else None,
            }
        )

        async def _open() -> AsyncStream[ChatEvent]:
            resp: AsyncIteratorHTTPResponse[str] = await self._requester.arequest(
                "post", url, True, cast=None, headers=headers, body=body
            )
            return AsyncStream(
                resp.data,
                fields=["event", "data"],
                handler=partial(_chat_stream_handler, raise_on_error=raise_on_error),
                raw_response=resp._raw_response,
            )

        return LazyAsyncStream(_open)

    async def clear(
        self,
        *,
        conversation_id: str,
        workflow_id: Optional[str] = None,
        **kwargs,
    ) -> ClearChatContextResult:
        """POST /v1/workflows/chat/clear"""
        url = f"{self._base_url}/v1/workflows/chat/clear"
        headers: Optional[dict] = kwargs.get("headers")
        body = remove_none_values(
            {
                "conversation_id": conversation_id,
                "workflow_id": workflow_id,
            }
        )
        return await self._requester.arequest(
            "post", url, False, cast=ClearChatContextResult, headers=headers, body=body
        )
