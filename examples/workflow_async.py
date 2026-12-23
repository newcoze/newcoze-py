"""
This example describes how to use the workflow with async.
"""

import logging
import os
import time

from newcoze import Client, TokenAuth, WorkflowExecuteStatus, setup_logging

# The SDK does not embed any endpoint: you must set the OpenAPI base url explicitly.
api_base = os.environ["NEWCOZE_API_BASE"]
api_token = os.environ["NEWCOZE_API_TOKEN"]

# Init the Client through the api key.
client = Client(auth=TokenAuth(token=api_token), base_url=api_base)
# Whether to print detailed logs
is_debug = os.getenv("DEBUG")
if is_debug:
    setup_logging(logging.DEBUG)


# Create a workflow instance in Client, copy the last number from the web link as the workflow's ID.
workflow_id = os.getenv("NEWCOZE_WORKFLOW_ID") or "your workflow id"

# Call the client.workflows.runs.create method to create a workflow run. The create method
# is a non-streaming chat and will return a WorkflowRunResult class.
workflow_run = client.workflows.runs.create(workflow_id=workflow_id, is_async=True)

print("Start async workflow run:", workflow_run.execute_id)

while True:
    run_history = client.workflows.runs.run_histories.retrieve(
        workflow_id=workflow_id, execute_id=workflow_run.execute_id
    )
    if run_history.execute_status == WorkflowExecuteStatus.FAIL:
        print("Workflow run fail:", run_history.error_message)
        break
    elif run_history.execute_status == WorkflowExecuteStatus.RUNNING:
        print("Workflow still running, sleep 1s and continue")
        time.sleep(1)
        continue
    else:
        print("Workflow run success:", run_history.output)
        break
