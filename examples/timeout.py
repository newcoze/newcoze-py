"""
How to configure timeout
"""

import os

import httpx

from newcoze import (  # noqa
    AsyncClient,
    AsyncHTTPClient,
    Client,
    SyncHTTPClient,
    TokenAuth,
)

# The SDK does not embed any endpoint: you must set the OpenAPI base url explicitly.
api_base = os.environ["NEWCOZE_API_BASE"]
api_token = os.environ["NEWCOZE_API_TOKEN"]


# Client is built on httpx, and supports passing a custom httpx.Client when initializing
# Client, and setting a timeout on the httpx.Client
http_client = SyncHTTPClient(
    timeout=httpx.Timeout(
        # 600s timeout on elsewhere
        timeout=600.0,
        # 5s timeout on connect
        connect=5.0,
    )
)
# Init the Client through the api key and custom timeout http client.
client = Client(auth=TokenAuth(token=api_token), base_url=api_base, http_client=http_client)

# The same is true for asynchronous clients
async_client = AsyncClient(
    auth=TokenAuth(token=api_token),
    base_url=api_base,
    http_client=AsyncHTTPClient(
        timeout=httpx.Timeout(
            # 600s timeout on elsewhere
            timeout=600.0,
            # 5s timeout on connect
            connect=5.0,
        )
    ),
)
