#!/usr/bin/env python3
# -*- coding: utf-8 -*-


import os

from newcoze import Client, TokenAuth

# The SDK does not embed any endpoint: you must set the OpenAPI base url explicitly.
api_base = os.environ["NEWCOZE_API_BASE"]
api_token = os.environ["NEWCOZE_API_TOKEN"]

# Init the Client through the api key.
client = Client(auth=TokenAuth(token=api_token), base_url=api_base)
# Create a workflow instance in Client, copy the last number from the web link as the workflow's ID.
workflow_id = os.getenv("NEWCOZE_WORKFLOW_ID") or "your workflow id"

# 获取工作流详细信息
workflow_info = client.workflows.retrieve(workflow_id=workflow_id)

print("workflow info:", workflow_info)
print("logid:", workflow_info.response.logid)
