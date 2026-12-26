# Newcoze Python SDK (`newcoze`)

Python SDK aligned 1:1 with the Newcoze OpenAPI v1 specification (`newcoze/docs/openapi.md`).

## Install

```bash
pip install newcoze
```

## Authentication

Only space-bound API Key authentication (`TokenAuth` / `AsyncTokenAuth`) is supported.
The SDK does not embed any endpoint: `base_url` is required and has to point at your own
Newcoze deployment.

```python
import os

from newcoze import Client, TokenAuth

client = Client(
    auth=TokenAuth(os.environ["NEWCOZE_API_TOKEN"]),
    base_url=os.environ["NEWCOZE_API_BASE"],
)
```

The asynchronous client is `newcoze.AsyncClient` with `newcoze.AsyncTokenAuth`.

## Supported Endpoints (11)

| Endpoint | Sync / Async Method |
|---|---|
| `GET /v1/workflows` | `client.workflows.list` |
| `GET /v1/workflows/:workflow_id` | `client.workflows.retrieve` |
| `POST /v1/workflows/run` | `client.workflows.runs.create` |
| `POST /v1/workflows/stream_run` | `client.workflows.runs.stream` |
| `POST /v1/workflows/resume` | `client.workflows.runs.resume` |
| `POST /v1/workflows/stream_resume` | `client.workflows.runs.stream_resume` |
| `GET /v1/workflows/:workflow_id/run_histories/:execute_id` | `client.workflows.runs.run_histories.retrieve` |
| `POST /v1/workflows/chat` | `client.workflows.chat.stream` |
| `POST /v1/workflows/chat/clear` | `client.workflows.chat.clear` |
| `GET /v1/datasets` | `client.datasets.list` |
| `POST /v1/datasets/retrieval` | `client.datasets.retrieve` |

## Error Handling

Business failures raise `newcoze.NewcozeAPIError` (carrying `code`, `msg`, `logid` and `debug_url`):

```python
from newcoze import NewcozeAPIError

try:
    client.workflows.retrieve(workflow_id=workflow_id)
except NewcozeAPIError as err:
    print(err.code, err.msg, err.logid, err.debug_url)
```

## Custom HTTP Client

The client is built on `httpx` and accepts a custom client, for example to tune timeouts:

```python
import httpx

from newcoze import Client, SyncHTTPClient, TokenAuth

http_client = SyncHTTPClient(timeout=httpx.Timeout(timeout=600.0, connect=5.0))
client = Client(auth=TokenAuth(token), base_url=base_url, http_client=http_client)
```

## Examples

Runnable examples live under [`examples/`](./examples); every one of them reads
`NEWCOZE_API_BASE` and `NEWCOZE_API_TOKEN` from the environment.

## Testing

```bash
pytest
```
