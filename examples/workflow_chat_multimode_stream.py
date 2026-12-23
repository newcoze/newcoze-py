import os

from newcoze import (
    ChatEventType,
    ChatInputMessage,
    Client,
    MessageObjectString,
    TokenAuth,
)

# The SDK does not embed any endpoint: you must set the OpenAPI base url explicitly.
api_token = os.environ["NEWCOZE_API_TOKEN"]
api_base = os.environ["NEWCOZE_API_BASE"]
workflow_id = os.getenv("NEWCOZE_WORKFLOW_ID") or "your workflow id"
image_url = os.getenv("IMAGE_URL", "https://example.com/image.png")

client = Client(auth=TokenAuth(token=api_token), base_url=api_base)

for event in client.workflows.chat.stream(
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
