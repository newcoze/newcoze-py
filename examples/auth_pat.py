"""
How to use a space API key to init the Newcoze client.

The SDK does not embed any endpoint, so you must set the OpenAPI base url explicitly:
    export NEWCOZE_API_BASE="https://your-newcoze-host"
    export NEWCOZE_API_TOKEN="ncz_xxx"
"""

import os

from newcoze import AsyncClient, AsyncTokenAuth, Client, TokenAuth

api_base = os.environ["NEWCOZE_API_BASE"]
api_token = os.environ["NEWCOZE_API_TOKEN"]

# The SDK offers the TokenAuth class for constructing an Auth class based on a fixed
# space API key. Meanwhile, the Client class enables the passing in of an Auth class to build
# a client client.
#
# Therefore, you can utilize the following code to initialize a client client, or an asynchronous
# client client


# Establish a synchronous client client by using the api key
client = Client(auth=TokenAuth(token=api_token), base_url=api_base)

# or
# Establish an asynchronous client client by using the api key
async_client = AsyncClient(auth=AsyncTokenAuth(token=api_token), base_url=api_base)
