import os

from cozepy import (
    COZE_CN_BASE_URL,
    ChatEventType,
    ChatInputMessage,
    Coze,
    MessageObjectString,
    TokenAuth,
)

coze_api_token = os.getenv("NEWCOZE_API_TOKEN") or os.getenv("COZE_API_TOKEN")
coze_api_base = os.getenv("NEWCOZE_API_BASE") or os.getenv("COZE_API_BASE") or COZE_CN_BASE_URL
workflow_id = os.getenv("NEWCOZE_WORKFLOW_ID") or os.getenv("COZE_WORKFLOW_ID")
image_url = os.getenv("IMAGE_URL", "https://example.com/image.png")

coze = Coze(auth=TokenAuth(token=coze_api_token), base_url=coze_api_base)

for event in coze.workflows.chat.stream(
    workflow_id=workflow_id,
    message=ChatInputMessage.build_objects(
        [
            MessageObjectString.build_text("Describe this image"),
            MessageObjectString.build_image(image_url),
        ]
    ),
):
    if event.event == ChatEventType.CONVERSATION_MESSAGE_DELTA and event.message:
        print(event.message.content, end="", flush=True)
    if event.event == ChatEventType.CONVERSATION_CHAT_COMPLETED and event.chat and event.chat.usage:
        print()
        print("token usage:", event.chat.usage.token_count)
