"""
This example describes how to use the workflow run_histories.
"""

import os

from newcoze import Client, TokenAuth  # noqa

# The SDK does not embed any endpoint: you must set the OpenAPI base url explicitly.
api_base = os.environ["NEWCOZE_API_BASE"]
api_token = os.environ["NEWCOZE_API_TOKEN"]

# Init the Client through the api key.
client = Client(auth=TokenAuth(token=api_token), base_url=api_base)
# Create a workflow instance in Client, copy the last number from the web link as the workflow's ID.
workflow_id = os.getenv("NEWCOZE_WORKFLOW_ID") or "your workflow id"
execute_id = os.getenv("NEWCOZE_EXECUTE_ID") or "execute id"

run_history = client.workflows.runs.run_histories.retrieve(workflow_id=workflow_id, execute_id=execute_id)
print("run_history:", run_history)
print("logid:", run_history.response.logid)
