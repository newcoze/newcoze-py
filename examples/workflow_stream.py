"""
This example describes how to use the workflow interface to stream chat.
"""

import json
import os

from newcoze import Client, Stream, TokenAuth, WorkflowEvent, WorkflowEventType  # noqa

# The SDK does not embed any endpoint: you must set the OpenAPI base url explicitly.
api_base = os.environ["NEWCOZE_API_BASE"]
api_token = os.environ["NEWCOZE_API_TOKEN"]

# Init the Client through the api key.
client = Client(auth=TokenAuth(token=api_token), base_url=api_base)
# Create a workflow instance in Client, copy the last number from the web link as the workflow's ID.
workflow_id = os.getenv("NEWCOZE_WORKFLOW_ID") or "your workflow id"
# parameters
parameters = json.loads(os.getenv("NEWCOZE_PARAMETERS") or "{}")


# The stream interface will return an iterator of WorkflowEvent. Developers should iterate
# through this iterator to obtain WorkflowEvent and handle them separately according to
# the type of WorkflowEvent.
def handle_workflow_iterator(stream: Stream[WorkflowEvent]):
    for event in stream:
        if event.event == WorkflowEventType.MESSAGE:
            print("got message", event.message)
        elif event.event == WorkflowEventType.ERROR:
            print("got error", event.error)
        elif event.event == WorkflowEventType.INTERRUPT:
            handle_workflow_iterator(
                client.workflows.runs.stream_resume(
                    workflow_id=workflow_id,
                    event_id=event.interrupt.interrupt_data.event_id,
                    resume_data="hey",
                    interrupt_type=event.interrupt.interrupt_data.type,
                )
            )


handle_workflow_iterator(
    client.workflows.runs.stream(
        workflow_id=workflow_id,
        parameters=parameters,
    )
)
