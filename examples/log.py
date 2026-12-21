"""
This example is for the configuration of logs.
"""

import logging
import os

from cozepy import setup_logging

# open debug logging, default is warning
setup_logging(level=logging.DEBUG)

# Get an access_token through personal access token or oauth.
coze_api_token = os.getenv("COZE_API_TOKEN")

from cozepy import Coze, TokenAuth  # noqa

# Init the Coze client through the access_token.
coze = Coze(auth=TokenAuth(token=coze_api_token or "mock"))

# Invoke a workflow run request with debug logging enabled.
workflow = coze.workflows.runs.create(
    workflow_id="workflow id",
)
