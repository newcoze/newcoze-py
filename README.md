# Newcoze Python SDK (`cozepy`)

Python SDK aligned 1:1 with the Newcoze OpenAPI v1 specification (`docs/openapi.md`).

## Authentication

Only space-bound API Key authentication (`TokenAuth` / `AsyncTokenAuth`) is supported:

```python
from cozepy import Coze, TokenAuth

coze = Coze(auth=TokenAuth("ncz_your_space_api_key"), base_url="http://localhost:8888")
```

## Supported Endpoints (11)

| Endpoint | Sync / Async Method |
|---|---|
| `GET /v1/workflows` | `coze.workflows.list` |
| `GET /v1/workflows/:workflow_id` | `coze.workflows.retrieve` |
| `POST /v1/workflows/run` | `coze.workflows.runs.create` |
| `POST /v1/workflows/stream_run` | `coze.workflows.runs.stream` |
| `POST /v1/workflows/resume` | `coze.workflows.runs.resume` |
| `POST /v1/workflows/stream_resume` | `coze.workflows.runs.stream_resume` |
| `GET /v1/workflows/:workflow_id/run_histories/:execute_id` | `coze.workflows.runs.run_histories.retrieve` |
| `POST /v1/workflows/chat` | `coze.workflows.chat.stream` |
| `POST /v1/workflows/chat/clear` | `coze.workflows.chat.clear` |
| `GET /v1/datasets` | `coze.datasets.list` |
| `POST /v1/datasets/retrieve` | `coze.datasets.retrieve` |
