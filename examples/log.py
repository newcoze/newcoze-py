"""
This example is for the configuration of logs.
"""

import logging
import os

from newcoze import setup_logging

# open debug logging, default is warning
setup_logging(level=logging.DEBUG)

# The SDK does not embed any endpoint: you must set the OpenAPI base url explicitly.
api_base = os.environ["NEWCOZE_API_BASE"]
api_token = os.environ["NEWCOZE_API_TOKEN"]

from newcoze import Client, TokenAuth  # noqa

# Init the Client through the api key.
client = Client(auth=TokenAuth(token=api_token), base_url=api_base)

# Invoke a workflow run request with debug logging enabled.
workflow = client.workflows.runs.create(
    workflow_id="workflow id",
)
