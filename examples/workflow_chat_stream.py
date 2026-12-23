import os

from newcoze import ChatEventType, ChatInputMessage, Client, TokenAuth

# The SDK does not embed any endpoint: you must set the OpenAPI base url explicitly.
api_token = os.environ["NEWCOZE_API_TOKEN"]
api_base = os.environ["NEWCOZE_API_BASE"]
workflow_id = os.getenv("NEWCOZE_WORKFLOW_ID") or "your workflow id"

client = Client(auth=TokenAuth(token=api_token), base_url=api_base)

conversation_id = None
for event in client.workflows.chat.stream(
    workflow_id=workflow_id,
    message=ChatInputMessage.build_text("How are you?"),
):
    if event.chat and event.chat.conversation_id:
        conversation_id = event.chat.conversation_id
    if event.event == ChatEventType.CONVERSATION_MESSAGE_DELTA and event.message:
        print(event.message.content, end="", flush=True)
    if event.event == ChatEventType.CONVERSATION_CHAT_COMPLETED and event.chat and event.chat.usage:
        print()
        print("token usage:", event.chat.usage.token_count)

if conversation_id:
    cleared = client.workflows.chat.clear(conversation_id=conversation_id, workflow_id=workflow_id)
    print("cleared context, new section_id:", cleared.id)
