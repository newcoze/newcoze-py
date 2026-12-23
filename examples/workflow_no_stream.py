"""
This example describes how to use the workflow interface to chat.
"""

import os

from newcoze import Client, TokenAuth

# The SDK does not embed any endpoint: you must set the OpenAPI base url explicitly.
api_base = os.environ["NEWCOZE_API_BASE"]
api_token = os.environ["NEWCOZE_API_TOKEN"]

# Init the Client through the api key.
client = Client(auth=TokenAuth(token=api_token), base_url=api_base)
# Create a workflow instance in Client, copy the last number from the web link as the workflow's ID.
workflow_id = os.getenv("NEWCOZE_WORKFLOW_ID") or "your workflow id"

# Call the client.workflows.runs.create method to create a workflow run. The create method
# is a non-streaming chat and will return a WorkflowRunResult class.
workflow = client.workflows.runs.create(
    workflow_id=workflow_id,
)

print("workflow.data", workflow.data)
