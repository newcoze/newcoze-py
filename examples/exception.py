"""
This example is for illustrating how to handle the abnormal errors in the process of using the sdk.
"""

import os

from newcoze import (
    Client,
    NewcozeAPIError,
    TokenAuth,
)

# The SDK does not embed any endpoint: you must set the OpenAPI base url explicitly.
api_base = os.environ["NEWCOZE_API_BASE"]
api_token = os.environ["NEWCOZE_API_TOKEN"]

# Init the Client through the api key.
client = Client(auth=TokenAuth(token=api_token), base_url=api_base)

# Invoke a workflow run request and handle NewcozeAPIError.
try:
    workflow = client.workflows.runs.create(
        workflow_id="workflow id",
    )
except NewcozeAPIError as e:
    print(e.code, e.msg, e.logid)
    raise  # for example, re-raise the error
