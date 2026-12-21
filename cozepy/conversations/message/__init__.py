import base64
import json
from typing import TYPE_CHECKING, Dict, List, Optional

from cozepy.model import AsyncLastIDPaged, CozeModel, DynamicStrEnum, HTTPRequest, LastIDPaged, LastIDPagedResponse
from cozepy.request import Requester
from cozepy.util import remove_url_trailing_slash

if TYPE_CHECKING:
    from .feedback import AsyncMessagesFeedbackClient, ConversationsMessagesFeedbackClient


class MessageRole(DynamicStrEnum):
    # Indicates that the content of the message is sent by the user.
    USER = "user"
    # Indicates that the content of the message is sent by the assistant.
    ASSISTANT = "assistant"


class MessageType(DynamicStrEnum):
    UNKNOWN = ""
    # User input content.
    # 用户输入内容。
    QUESTION = "question"
    # The message content returned to the user, supporting incremental return.
    # 返回给用户的消息内容，支持增量返回。
    ANSWER = "answer"
    # Intermediate results of the function (function call) called during the conversation process.
    # 对话过程中调用函数（function call）的中间结果。
    FUNCTION_CALL = "function_call"
    # Results returned after calling the tool (function call).
    # 调用工具（function call）后返回的结果。
    TOOL_OUTPUT = "tool_output"
    # Results returned after calling the tool (function call).
    # 调用工具（function call）后返回的结果。
    TOOL_RESPONSE = "tool_response"
    # Follow-up question suggestion content. Not supported as an input parameter.
    # 推荐问题相关的回复内容。不支持在请求中作为入参。
    FOLLOW_UP = "follow_up"
    # Verbose JSON packet indicating completion of multiple answers. Not supported as an input parameter.
    # 多 answer 场景下，服务端会返回一个 verbose 包。不支持在请求中作为入参。
    VERBOSE = "verbose"


class MessageContentType(DynamicStrEnum):
    # Text.
    # 文本。
    TEXT = "text"
    # Multimodal content, that is, a combination of text and files, or a combination of text and images.
    # 多模态内容，即文本和文件的组合、文本和图片的组合。
    OBJECT_STRING = "object_string"
    # message card. This enum value only appears in the interface response and is not supported as an input parameter.
    # 卡片。此枚举值仅在接口响应中出现，不支持作为入参。
    CARD = "card"
    # PCM audio clip with a sampling rate of 24kHz, raw 16 bit, 1 channel, little-endian.
    # 采样率 24kHz，raw 16 bit, 1 channel, little-endian 的 pcm 音频片段。
    AUDIO = "audio"


class MessageObjectStringType(DynamicStrEnum):
    """
    The content type of the multimodal message.
    """

    TEXT = "text"
    FILE = "file"
    IMAGE = "image"
    AUDIO = "audio"


class MessageObjectString(CozeModel):
    # The content type of the multimodal message.
    # 多模态消息内容类型
    type: MessageObjectStringType
    # Text content. Required when type is text.
    # 文本内容。
    text: Optional[str] = None
    # The ID of the file or image content.
    # 在 type 为 file 或 image 时，file_id 和 file_url 应至少指定一个。
    file_id: Optional[str] = None
    # The online address of the file or image content. Must be a valid address that is publicly accessible.
    # 文件或图片内容的在线地址。必须是可公共访问的有效地址。
    file_url: Optional[str] = None

    @staticmethod
    def build_text(text: str):
        return MessageObjectString(type=MessageObjectStringType.TEXT, text=text)

    @staticmethod
    def build_image(file_id: Optional[str] = None, file_url: Optional[str] = None):
        if not file_id and not file_url:
            raise ValueError("file_id or file_url must be specified")

        return MessageObjectString(type=MessageObjectStringType.IMAGE, file_id=file_id, file_url=file_url)

    @staticmethod
    def build_file(file_id: Optional[str] = None, file_url: Optional[str] = None):
        if not file_id and not file_url:
            raise ValueError("file_id or file_url must be specified")

        return MessageObjectString(type=MessageObjectStringType.FILE, file_id=file_id, file_url=file_url)

    @staticmethod
    def build_audio(file_id: Optional[str] = None, file_url: Optional[str] = None):
        if not file_id and not file_url:
            raise ValueError("file_id or file_url must be specified")

        return MessageObjectString(type=MessageObjectStringType.AUDIO, file_id=file_id, file_url=file_url)


class Message(CozeModel):
    # The entity that sent this message.
    role: MessageRole
    # The type of message.
    type: MessageType = MessageType.UNKNOWN
    # The content of the message. It supports various types of content, including plain text, multimodal (a mix of text, images, and files), message cards, and more.
    content: str
    # The type of message content.
    content_type: MessageContentType
    # Additional information when creating a message, and this additional information will also be returned when retrieving messages.
    meta_data: Optional[Dict[str, str]] = None
    id: Optional[str] = None
    conversation_id: Optional[str] = None
    # section_id is used to distinguish the context sections of the session history. The same section is one context.
    section_id: Optional[str] = None
    chat_id: Optional[str] = None
    created_at: Optional[int] = None
    updated_at: Optional[int] = None
    reasoning_content: Optional[str] = None

    @staticmethod
    def build_user_question_text(content: str, meta_data: Optional[Dict[str, str]] = None) -> "Message":
        return Message(
            role=MessageRole.USER,
            type=MessageType.QUESTION,
            content=content,
            content_type=MessageContentType.TEXT,
            meta_data=meta_data,
        )

    @staticmethod
    def build_user_question_objects(
        objects: List[MessageObjectString], meta_data: Optional[Dict[str, str]] = None
    ) -> "Message":
        return Message(
            role=MessageRole.USER,
            type=MessageType.QUESTION,
            content=json.dumps([obj.model_dump() for obj in objects]),
            content_type=MessageContentType.OBJECT_STRING,
            meta_data=meta_data,
        )

    @staticmethod
    def build_assistant_answer(content: str, meta_data: Optional[Dict[str, str]] = None) -> "Message":
        return Message(
            role=MessageRole.ASSISTANT,
            type=MessageType.ANSWER,
            content=content,
            content_type=MessageContentType.TEXT,
            meta_data=meta_data,
        )

    def get_audio(self) -> Optional[bytes]:
        if self.content_type == MessageContentType.AUDIO:
            return base64.b64decode(self.content)
        return b""


class _PrivateListMessageResp(CozeModel, LastIDPagedResponse[Message]):
    first_id: str
    last_id: str
    has_more: bool
    items: List[Message]

    def get_first_id(self) -> str:
        return self.first_id

    def get_last_id(self) -> str:
        return self.last_id

    def get_has_more(self) -> bool:
        return self.has_more

    def get_items(self) -> List[Message]:
        return self.items


class MessagesClient(object):
    """
    Message class.
    """

    def __init__(self, base_url: str, requester: Requester):
        self._base_url = remove_url_trailing_slash(base_url)
        self._requester = requester

        self._feedback: Optional["ConversationsMessagesFeedbackClient"] = None

    def create(
        self,
        *,
        conversation_id: str,
        role: MessageRole,
        content: str,
        content_type: MessageContentType,
        meta_data: Optional[Dict[str, str]] = None,
        **kwargs,
    ) -> Message:
        """
        创建消息

        创建一条消息，并将其添加到指定的会话中。
        会话、对话和消息的概念说明，可参考[基础概念](https://www.coze.cn/docs/developer_guides/coze_api_overview#4a288f73)。
        消息在服务端的保存时长为 180 天，到期后自动删除。你也可以调用[删除消息](https://www.coze.cn/docs/developer_guides/delete_message)接口，手动从会话中删除消息。
        你可以通过[查看消息列表](https://www.coze.cn/open/docs/developer_guides/list_message)查询指定会话（conversation）中的所有消息。

        :param conversation_id: Conversation ID，即会话的唯一标识。你可以在[发起对话](https://www.coze.cn/docs/developer_guides/chat_v3)接口 Response 中查看 conversation_id 字段。
        :param role: 已TODO 字段打平
        :param content: 内容
        """
        url = f"{self._base_url}/v1/conversation/message/create"
        params = {
            "conversation_id": conversation_id,
        }
        headers: Optional[dict] = kwargs.get("headers")
        body = {
            "role": role,
            "content": content,
            "content_type": content_type,
            "meta_data": meta_data,
        }
        return self._requester.request("post", url, False, cast=Message, params=params, headers=headers, body=body)

    def retrieve(self, *, conversation_id: str, message_id: str, **kwargs) -> Message:
        """
        查看消息详情

        查看指定消息的详细信息。

        :param conversation_id: Conversation ID，即会话的唯一标识。你可以在[发起对话](https://www.coze.cn/docs/developer_guides/chat_v3)接口 Response 中查看 conversation_id 字段的值。
        :param message_id: Message ID，即消息的唯一标识。
        """
        url = f"{self._base_url}/v1/conversation/message/retrieve"
        params = {
            "conversation_id": conversation_id,
            "message_id": message_id,
        }
        headers: Optional[dict] = kwargs.get("headers")
        return self._requester.request("get", url, False, cast=Message, params=params, headers=headers)

    def update(
        self,
        *,
        conversation_id: str,
        message_id: str,
        content: Optional[str] = None,
        content_type: Optional[MessageContentType] = None,
        meta_data: Optional[Dict[str, str]] = None,
        **kwargs,
    ) -> Message:
        """
        修改消息

        修改一条消息，支持修改消息内容、附加内容和消息类型。

        :param conversation_id: Conversation ID，即会话的唯一标识。可以在[发起对话](https://www.coze.cn/docs/developer_guides/chat_v3)接口 Response 中查看 conversation_id 字段。
        :param message_id: Message ID，即消息的唯一标识。
        :param content: 内容
        """
        url = f"{self._base_url}/v1/conversation/message/modify"
        params = {
            "conversation_id": conversation_id,
            "message_id": message_id,
        }
        headers: Optional[dict] = kwargs.get("headers")
        body = {
            "content": content,
            "content_type": content_type,
            "meta_data": meta_data,
        }
        return self._requester.request(
            "post", url, False, cast=Message, params=params, headers=headers, body=body, data_field="message"
        )

    def delete(self, *, conversation_id: str, message_id: str, **kwargs) -> Message:
        """
        删除消息

        调用接口在指定会话中删除消息。
        暂不支持批量操作，需要逐条删除。
        删除指定 message id 对应的消息。如果消息 type=answer，会同步删除与之相关的 verbose、function_call 等中间态消息，但不支持仅删除某一条中间态消息。
        删除消息后，无法通过查看消息列表或查看对话消息详情接口查看已删除的这些消息。

        :param conversation_id: 待删除的消息所属的会话 ID。
        :param message_id: 待删除的消息 ID，你可以选择删除会话中的 question 消息和 answer 消息。 * 待删除消息必须属于 conversation_id 指定的会话。 * 仅支持删除 type=answer 或 question 的消息，不支持单独删除 function_call 等中间态消息。当删除 type=answer 的消息时，系统会同步删除与之关联的 function_call 等中间态消息。
        """
        url = f"{self._base_url}/v1/conversation/message/delete"
        params = {
            "conversation_id": conversation_id,
            "message_id": message_id,
        }
        headers: Optional[dict] = kwargs.get("headers")
        return self._requester.request("post", url, False, cast=Message, params=params, headers=headers)

    def list(
        self,
        *,
        conversation_id: str,
        order: str = "desc",
        chat_id: Optional[str] = None,
        before_id: Optional[str] = None,
        after_id: Optional[str] = None,
        limit: int = 50,
    ) -> LastIDPaged[Message]:
        """
        Get the message list of a specified conversation.

        docs en: https://www.coze.com/docs/developer_guides/list_message
        docs zh: https://www.coze.cn/docs/developer_guides/list_message

        :param conversation_id: The ID of the conversation.
        :param order: The sorting method for the message list.
        :param chat_id: The ID of the Chat.
        :param before_id: Get messages before the specified position.
        :param after_id: Get messages after the specified position.
        :param limit: The amount of data returned per query. Default is 50, with a range of 1 to 50.
        :return: The message list of the specified conversation.
        """
        url = f"{self._base_url}/v1/conversation/message/list"
        params = {
            "conversation_id": conversation_id,
        }

        def request_maker(i_before_id: str, i_after_id: str) -> HTTPRequest:
            return self._requester.make_request(
                "POST",
                url,
                json={
                    "order": order,
                    "chat_id": chat_id,
                    "before_id": i_before_id if i_before_id else None,
                    "after_id": i_after_id if i_after_id else None,
                    "limit": limit,
                },
                params=params,
                cast=_PrivateListMessageResp,
                stream=False,
            )

        return LastIDPaged(
            before_id=before_id or "",
            after_id=after_id or "",
            requestor=self._requester,
            request_maker=request_maker,
        )

    @property
    def feedback(self) -> "ConversationsMessagesFeedbackClient":
        if not self._feedback:
            from .feedback import ConversationsMessagesFeedbackClient

            self._feedback = ConversationsMessagesFeedbackClient(self._base_url, self._requester)
        return self._feedback


class AsyncMessagesClient(object):
    """
    Message class.
    """

    def __init__(self, base_url: str, requester: Requester):
        self._base_url = remove_url_trailing_slash(base_url)
        self._requester = requester

        self._feedback: Optional["AsyncMessagesFeedbackClient"] = None

    async def create(
        self,
        *,
        conversation_id: str,
        role: MessageRole,
        content: str,
        content_type: MessageContentType,
        meta_data: Optional[Dict[str, str]] = None,
        **kwargs,
    ) -> Message:
        """
        创建消息

        创建一条消息，并将其添加到指定的会话中。
        会话、对话和消息的概念说明，可参考[基础概念](https://www.coze.cn/docs/developer_guides/coze_api_overview#4a288f73)。
        消息在服务端的保存时长为 180 天，到期后自动删除。你也可以调用[删除消息](https://www.coze.cn/docs/developer_guides/delete_message)接口，手动从会话中删除消息。
        你可以通过[查看消息列表](https://www.coze.cn/open/docs/developer_guides/list_message)查询指定会话（conversation）中的所有消息。

        :param conversation_id: Conversation ID，即会话的唯一标识。你可以在[发起对话](https://www.coze.cn/docs/developer_guides/chat_v3)接口 Response 中查看 conversation_id 字段。
        :param role: 已TODO 字段打平
        :param content: 内容
        """
        url = f"{self._base_url}/v1/conversation/message/create"
        params = {
            "conversation_id": conversation_id,
        }
        headers: Optional[dict] = kwargs.get("headers")
        body = {
            "role": role,
            "content": content,
            "content_type": content_type,
            "meta_data": meta_data,
        }
        return await self._requester.arequest(
            "post", url, False, cast=Message, params=params, headers=headers, body=body
        )

    async def retrieve(self, *, conversation_id: str, message_id: str, **kwargs) -> Message:
        """
        查看消息详情

        查看指定消息的详细信息。

        :param conversation_id: Conversation ID，即会话的唯一标识。你可以在[发起对话](https://www.coze.cn/docs/developer_guides/chat_v3)接口 Response 中查看 conversation_id 字段的值。
        :param message_id: Message ID，即消息的唯一标识。
        """
        url = f"{self._base_url}/v1/conversation/message/retrieve"
        params = {
            "conversation_id": conversation_id,
            "message_id": message_id,
        }
        headers: Optional[dict] = kwargs.get("headers")
        return await self._requester.arequest("get", url, False, cast=Message, params=params, headers=headers)

    async def update(
        self,
        *,
        conversation_id: str,
        message_id: str,
        content: Optional[str] = None,
        content_type: Optional[MessageContentType] = None,
        meta_data: Optional[Dict[str, str]] = None,
        **kwargs,
    ) -> Message:
        """
        修改消息

        修改一条消息，支持修改消息内容、附加内容和消息类型。

        :param conversation_id: Conversation ID，即会话的唯一标识。可以在[发起对话](https://www.coze.cn/docs/developer_guides/chat_v3)接口 Response 中查看 conversation_id 字段。
        :param message_id: Message ID，即消息的唯一标识。
        :param content: 内容
        """
        url = f"{self._base_url}/v1/conversation/message/modify"
        params = {
            "conversation_id": conversation_id,
            "message_id": message_id,
        }
        headers: Optional[dict] = kwargs.get("headers")
        body = {
            "content": content,
            "content_type": content_type,
            "meta_data": meta_data,
        }
        return await self._requester.arequest(
            "post", url, False, cast=Message, params=params, headers=headers, body=body, data_field="message"
        )

    async def delete(self, *, conversation_id: str, message_id: str, **kwargs) -> Message:
        """
        删除消息
        暂不支持批量操作，需要逐条删除。
        删除指定 message id 对应的消息。
        如果消息 type=answer，会同步删除与之相关的 verbose、function_call 等中间态消息，但不支持仅删除某一条中间态消息。
        删除消息后，无法通过 查看消息列表 或 查看对话消息详情 接口查看已删除的这些消息。
        调用接口在指定会话中删除消息。
        :param conversation_id: 待删除的消息所属的会话 ID。
        :param message_id: 待删除的消息 ID，你可以选择删除会话中的 question 消息和 answer 消息。
        * 待删除消息必须属于 conversation_id 指定的会话。
        * 仅支持删除 type=answer 或 question 的消息，不支持单独删除 function_call 等中间态消息。
        当删除 type=answer 的消息时，系统会同步删除与之关联的 function_call 等中间态消息。
        """
        url = f"{self._base_url}/v1/conversation/message/delete"
        params = {
            "conversation_id": conversation_id,
            "message_id": message_id,
        }
        headers: Optional[dict] = kwargs.get("headers")
        return await self._requester.arequest("post", url, False, cast=Message, params=params, headers=headers)

    async def list(
        self,
        *,
        conversation_id: str,
        order: str = "desc",
        chat_id: Optional[str] = None,
        before_id: Optional[str] = None,
        after_id: Optional[str] = None,
        limit: int = 50,
    ) -> AsyncLastIDPaged[Message]:
        """
        Get the message list of a specified conversation.

        docs en: https://www.coze.com/docs/developer_guides/list_message
        docs zh: https://www.coze.cn/docs/developer_guides/list_message

        :param conversation_id: The ID of the conversation.
        :param order: The sorting method for the message list.
        :param chat_id: The ID of the Chat.
        :param before_id: Get messages before the specified position.
        :param after_id: Get messages after the specified position.
        :param limit: The amount of data returned per query. Default is 50, with a range of 1 to 50.
        :return: The message list of the specified conversation.
        """
        url = f"{self._base_url}/v1/conversation/message/list"
        params = {
            "conversation_id": conversation_id,
        }

        async def request_maker(i_before_id: str, i_after_id: str) -> HTTPRequest:
            return await self._requester.amake_request(
                "POST",
                url,
                json={
                    "order": order,
                    "chat_id": chat_id,
                    "before_id": i_before_id if i_before_id else None,
                    "after_id": i_after_id if i_after_id else None,
                    "limit": limit,
                },
                params=params,
                cast=_PrivateListMessageResp,
                stream=False,
            )

        return await AsyncLastIDPaged.build(
            before_id=before_id or "",
            after_id=after_id or "",
            requestor=self._requester,
            request_maker=request_maker,
        )

    @property
    def feedback(self) -> "AsyncMessagesFeedbackClient":
        if not self._feedback:
            from .feedback import AsyncMessagesFeedbackClient

            self._feedback = AsyncMessagesFeedbackClient(self._base_url, self._requester)
        return self._feedback
