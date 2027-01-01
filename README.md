# Newcoze Python SDK (`newcoze`)

Official Python SDK for the **Newcoze OpenAPI v1** (`/v1/*`): workflows, chatflows, and knowledge datasets.

Built on **httpx** and **Pydantic v2**, providing synchronous (`Client`) and asynchronous (`AsyncClient`) clients. Current version: **`1.0.0`** (`newcoze.VERSION`). License: **MIT**.

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

- Repository: <https://github.com/newcoze/newcoze-py> (default branch `main`, no Git tags yet)
- Official documentation (planned domain `docs.newcoze.com`, hosted on Cloudflare Pages once deployed — not live yet):
  - Quickstart: [中文](https://docs.newcoze.com/sdk/python/quickstart) | [English](https://docs.newcoze.com/en/sdk/python/quickstart)
  - SDK overview: [中文](https://docs.newcoze.com/sdk/python/) | [English](https://docs.newcoze.com/en/sdk/python/)
  - Workflows / Chatflows / Datasets / Errors: [中文 `/sdk/python/workflows`](https://docs.newcoze.com/sdk/python/workflows) · [English `/en/sdk/python/workflows`](https://docs.newcoze.com/en/sdk/python/workflows) (also `chatflows`, `datasets`, `errors`)
  - Newcoze server deployment: [Installation (中文)](https://docs.newcoze.com/guide/installation) | [Installation (English)](https://docs.newcoze.com/en/guide/installation)
  - OpenAPI overview: [中文](https://docs.newcoze.com/api/) | [English](https://docs.newcoze.com/en/api/)

## Scope and Boundaries

- Covers **all 12 `/v1/*` OpenAPI endpoints**, authenticated with a workspace API key (`sk-...`) via `Authorization: Bearer <token>`.
- **Does not** wrap Studio's internal `/api/*` endpoints (which use browser session cookies) for managing workspaces, publishing flows, uploading documents, MCP, Skills, or API keys themselves. Perform those in the Newcoze console.
- Only calls **published** workflows/chatflows and **enabled, published** built-in datasets (external datasets use version `external`). Drafts cannot be run or retrieved via OpenAPI.
- **Chat is streaming-only**: `POST /v1/workflows/chat` is always SSE, so the SDK exposes **only `workflows.chat.stream`** — there is **no synchronous chat method** in any of the five Newcoze SDKs.
- The SDK embeds **no default base URL** and does not auto-read environment variables: pass `base_url` and `auth` explicitly (reading `NEWCOZE_API_BASE` / `NEWCOZE_API_TOKEN` in your own code is recommended).

## Installation

> **`newcoze` is NOT on PyPI.** `pip install newcoze` fails (the PyPI project name returns HTTP 404). Install from Git or local source instead.

Requirements:
- Python `>=3.8,<4.0` (declared as `python = "^3.8"` in `pyproject.toml`; Python 3.10+ recommended, verified on 3.12).
- Git (for `git+https://...` installs).
- Dependencies `httpx ^0.28.0`, `pydantic ^2.5.0`, `typing-extensions ^4.3.0`, `distro ^1.9.0` are all on PyPI and installed automatically by pip — **installing `newcoze` from source works standalone**, no extra Newcoze repos needed.

### Option A: Install directly from GitHub (recommended)

```bash
python -m venv .venv
# Linux / macOS:
source .venv/bin/activate
# Windows PowerShell:
# .venv\Scripts\Activate.ps1

# Follow main branch
pip install git+https://github.com/newcoze/newcoze-py.git

# Or pin to an exact commit SHA for reproducible builds:
# pip install git+https://github.com/newcoze/newcoze-py.git@<commit-sha>
```

### Option B: Install from a local clone

```bash
git clone https://github.com/newcoze/newcoze-py.git
cd newcoze-py
pip install .          # non-editable; use `pip install -e .` only when developing the SDK itself
```

Verify the installation:

```bash
python -c "import newcoze; print(newcoze.VERSION)"
# 1.0.0
```

> **Future PyPI publication (planned — not available today)**: Once the package is published to PyPI, installation will simply be `pip install newcoze`. Do not use that command at this stage (it currently fails with 404).

## Configuration and API Key Scopes

```bash
export NEWCOZE_API_BASE="http://localhost:8888"     # Root URL of your Newcoze server — do NOT append /v1
export NEWCOZE_API_TOKEN="sk-your-api-key"          # Workspace API key created in /admin/api-keys
export NEWCOZE_WORKFLOW_ID="your-published-workflow-id"
```

Windows PowerShell:

```powershell
$env:NEWCOZE_API_BASE = "http://localhost:8888"
$env:NEWCOZE_API_TOKEN = "sk-your-api-key"
$env:NEWCOZE_WORKFLOW_ID = "your-published-workflow-id"
```

Create API keys in **Admin Console → API Keys (`/admin/api-keys`)**. Assign least-privilege scopes:

| Scope | SDK methods covered |
| --- | --- |
| `workflows:read` | `workflows.list`, `workflows.retrieve`, `workflows.runs.run_histories.retrieve` |
| `workflows:run` | `workflows.runs.create`, `runs.stream`, `runs.resume`, `runs.stream_resume`, `workflows.chat.stream`, `workflows.chat.clear` |
| `datasets:read` | `datasets.list`, `datasets.list_versions` (**does NOT include retrieval**) |
| `datasets:retrieve` | `datasets.retrieve` (**separate scope** — a key with only `datasets:read` gets HTTP 403) |
| `"*"` | Wildcard for all of the above |

> Note: The current Admin Console create-key dialog does not expose a scope selector, so keys created there default to `["*"]`. For restricted least-privilege keys, create them through the admin API with explicit `scopes`.

All resource IDs (`workflow_id`, `dataset_id`, `knowledge_id`, `execute_id`, `conversation_id`, …) are **strings** — never convert them to integers.

## Quickstart

### Synchronous client (`Client`)

```python
import json
import os

from newcoze import Client, SyncHTTPClient, TokenAuth

api_base = os.environ["NEWCOZE_API_BASE"]
api_token = os.environ["NEWCOZE_API_TOKEN"]
workflow_id = os.getenv("NEWCOZE_WORKFLOW_ID", "your-published-workflow-id")

with SyncHTTPClient() as http_client:
    client = Client(
        auth=TokenAuth(token=api_token),
        base_url=api_base,
        http_client=http_client,
    )

    # 1. List published workflows (current page in page.items)
    page = client.workflows.list(workflow_mode="workflow", page_num=1, page_size=10)
    print(f"total workflows: {page.total}")
    for wf in page.items:
        print(wf.workflow_id, wf.workflow_name, wf.workflow_mode, wf.latest_version)

    # 2. Run a workflow synchronously (parameters keys match Start node variables)
    result = client.workflows.runs.create(
        workflow_id=workflow_id,
        parameters={"query": "What is the headphone warranty policy?"},
    )
    print("execute_id:", result.execute_id)
    print("logid:", result.logid)
    # NOTE: result.data is a JSON *string* (Optional[str]), not a dict — parse it again:
    output = json.loads(result.data) if result.data else None
    print("parsed output:", output)
```

### Asynchronous client (`AsyncClient`)

Use `AsyncTokenAuth` (passing sync `TokenAuth` to `AsyncClient` raises a `DeprecationWarning`):

```python
import asyncio
import json
import os

from newcoze import AsyncClient, AsyncHTTPClient, AsyncTokenAuth

api_base = os.environ["NEWCOZE_API_BASE"]
api_token = os.environ["NEWCOZE_API_TOKEN"]
workflow_id = os.getenv("NEWCOZE_WORKFLOW_ID", "your-published-workflow-id")


async def main():
    async with AsyncHTTPClient() as http_client:
        client = AsyncClient(
            auth=AsyncTokenAuth(token=api_token),
            base_url=api_base,
            http_client=http_client,
        )

        page = await client.workflows.list(page_num=1, page_size=10)
        print(f"total workflows: {page.total}")

        result = await client.workflows.runs.create(
            workflow_id=workflow_id,
            parameters={"query": "What is the headphone warranty policy?"},
        )
        print("execute_id:", result.execute_id)
        print("output:", json.loads(result.data) if result.data else None)


asyncio.run(main())
```

### Async method rules

- Non-stream methods on `AsyncClient` are coroutines: call them with `await` (`list`, `retrieve`, `runs.create`, `run_histories.retrieve`, `runs.resume`, `chat.clear`, `datasets.list`, `datasets.retrieve`, `datasets.list_versions`).
- Stream methods on `AsyncClient` (`runs.stream`, `runs.stream_resume`, `chat.stream`) return a lazy `LazyAsyncStream` from a normal `def` method: write **`async for event in client.workflows.runs.stream(...):` directly — do NOT put `await` on `.stream(...)`**. Pre-stream errors are raised when iteration begins (or when `stream` is awaited), so wrap the whole `async for` block in `try/except`. Each stream object is single-consumer.
- Pagination: iterating `for wf in page` / `async for wf in page` **auto-fetches all pages**; iterate `page.items` if you only want the current page.

## Client Lifecycle, Timeouts, and Retries

Exact constructor signatures:

```text
Client(auth: Auth, base_url: str, http_client: Optional[SyncHTTPClient] = None)
AsyncClient(auth: Auth, base_url: str, http_client: Optional[AsyncHTTPClient] = None)
TokenAuth(token: str)
AsyncTokenAuth(token: str)
```

- **`Client` and `AsyncClient` do NOT support `with` / `async with`, and have NO public `close()` / `aclose()` methods.** Always manage connection pools via `with SyncHTTPClient() as http_client:` or `async with AsyncHTTPClient() as http_client:` and pass `http_client=http_client`. (If omitted, an internal lazy client is created on first request and only reclaimed at process exit.)
- `base_url` trailing slashes are stripped automatically; passing an empty `base_url` raises `ValueError`; an empty token in `TokenAuth("")` triggers `AssertionError`.
- **Default timeout**: `DEFAULT_TIMEOUT = httpx.Timeout(timeout=600.0, connect=5.0)` — 5s connect timeout, 600s (10 min) read/write/pool timeout, designed for long LLM workflows. `DEFAULT_CONNECTION_LIMITS` is `httpx.Limits(max_connections=1000, max_keepalive_connections=100)`, `follow_redirects=True`.
- **Custom timeouts**: methods do **not** accept a `timeout` parameter (`**kwargs` ignores everything except `headers`). Configure timeout on `SyncHTTPClient` / `AsyncHTTPClient`:

  ```python
  import httpx
  from newcoze import Client, SyncHTTPClient, TokenAuth

  http_client = SyncHTTPClient(
      timeout=httpx.Timeout(timeout=120.0, connect=5.0),
      limits=httpx.Limits(max_connections=100, max_keepalive_connections=20),
  )
  client = Client(auth=TokenAuth(token="sk-your-api-key"), base_url="http://localhost:8888", http_client=http_client)
  ```

- **Retries**: There is no built-in business retry (`max_retries` is not supported). `httpx.HTTPTransport(retries=3)` passed via `transport=` only retries TCP connection establishment, not HTTP 5xx/429. Implement backoff in your own code, and avoid blind retries of non-idempotent `runs.create` calls (the server may already be executing; poll with `run_histories.retrieve` once you have `execute_id`).
- **Keyword-only arguments**: Almost all parameters are keyword-only (`*`), e.g. `workflow_id=...`. The only positional-or-keyword parameter is `dataset_id` in `datasets.list_versions(dataset_id, ...)`.
- **Logging**: Uses Python logger `"newcoze"` (default level `WARNING`). Adjust with `from newcoze import setup_logging; setup_logging(logging.ERROR)` (`DEBUG` logs payloads — avoid in production).

## All 12 Endpoints

| # | HTTP endpoint | Python method (sync form; on `AsyncClient` apply async rules above) | Required scope |
| --- | --- | --- | --- |
| 1 | `GET /v1/workflows` | `client.workflows.list(workflow_mode=..., page_num=..., page_size=...)` | `workflows:read` |
| 2 | `GET /v1/workflows/{workflow_id}` | `client.workflows.retrieve(workflow_id=..., include_input_output=True)` | `workflows:read` |
| 3 | `POST /v1/workflows/run` | `client.workflows.runs.create(workflow_id=..., parameters=..., is_async=False)` | `workflows:run` |
| 4 | `POST /v1/workflows/stream_run` | `client.workflows.runs.stream(workflow_id=..., parameters=..., raise_on_error=True)` | `workflows:run` |
| 5 | `GET /v1/workflows/{workflow_id}/run_histories/{execute_id}` | `client.workflows.runs.run_histories.retrieve(workflow_id=..., execute_id=...)` | `workflows:read` |
| 6 | `POST /v1/workflows/resume` | `client.workflows.runs.resume(workflow_id=..., event_id=..., resume_data=..., interrupt_type=...)` | `workflows:run` |
| 7 | `POST /v1/workflows/stream_resume` | `client.workflows.runs.stream_resume(workflow_id=..., event_id=..., resume_data=..., interrupt_type=...)` | `workflows:run` |
| 8 | `POST /v1/workflows/chat` (SSE) | `client.workflows.chat.stream(workflow_id=..., message=..., conversation_id=...)` | `workflows:run` |
| 9 | `POST /v1/workflows/chat/clear` | `client.workflows.chat.clear(conversation_id=..., workflow_id=...)` | `workflows:run` |
| 10 | `GET /v1/datasets` | `client.datasets.list(name=..., page_num=..., page_size=...)` | `datasets:read` |
| 11 | `POST /v1/datasets/retrieval` | `client.datasets.retrieve(knowledge_id=..., query=..., retrieval_setting=RetrievalSetting(...))` | `datasets:retrieve` |
| 12 | `GET /v1/datasets/{dataset_id}/versions` | `client.datasets.list_versions(dataset_id, page_num=..., page_size=...)` | `datasets:read` |

### Common pitfalls

- **`data` double encoding**: Non-stream `runs.create` and `runs.resume` return `WorkflowRunResult` whose `.data` is `Optional[str]` (`json.loads` needed) while `.execute_id`, `.debug_url`, `.usage`, `.interrupt_data` are already model attributes. End-node fields inside `data` may themselves be JSON strings depending on your End node config.
- **Run history path and return type**: The method is **`client.workflows.runs.run_histories.retrieve(...)`** (not `workflows.run_histories`, not `runs.history`/`runs.retrieve`), and the HTTP path contains `{workflow_id}`. Although raw HTTP `data` is an array, this method returns **`data[0]` — a single `WorkflowRunHistory` object, NOT a list** (`history.execute_status` is `"Success"`, `"Running"`, `"Fail"`, or `"Interrupted"`).

## Streaming Workflows

```python
import json
import os
from newcoze import Client, NewcozeAPIError, SyncHTTPClient, TokenAuth, WorkflowEventType

workflow_id = os.environ["NEWCOZE_WORKFLOW_ID"]

with SyncHTTPClient() as http_client:
    client = Client(
        auth=TokenAuth(token=os.environ["NEWCOZE_API_TOKEN"]),
        base_url=os.environ["NEWCOZE_API_BASE"],
        http_client=http_client,
    )

    try:
        # Note: Done events are consumed internally by the Python SDK and are NEVER yielded.
        # The for-loop simply ends after the last effective event.
        for event in client.workflows.runs.stream(
            workflow_id=workflow_id,
            parameters={"query": "Tell me about the warranty policy"},
        ):
            if event.event == WorkflowEventType.MESSAGE and event.message:
                msg = event.message
                if msg.node_is_finish:
                    print("\nFinal node output (JSON string):", msg.content)
                else:
                    print(f"[{msg.node_title}] {msg.content}", end="", flush=True)
            elif event.event == WorkflowEventType.INTERRUPT and event.interrupt:
                idata = event.interrupt.interrupt_data
                print("\nInterrupted, event_id =", idata.event_id, "type =", idata.type)
    except NewcozeAPIError as e:
        print("Run failed:", e.code, e.msg, "logid =", e.logid, "debug_url =", e.debug_url)
```

### Interrupt and resume

`resume_data` must be a **string** (pass `json.dumps(...)` for form/JSON input nodes). `interrupt_type` comes from `interrupt_data.type` (e.g. `5` for input node, `2` for question node):

```python
import json

# Loop while the workflow interrupts (e.g. InputReceiver node) and resume with user input
while res.interrupt_data is not None:
    idata = res.interrupt_data
    user_form = {"reason": "device not charging"}  # keys must match idata.required_parameters
    res = client.workflows.runs.resume(
        workflow_id=workflow_id,
        event_id=idata.event_id,
        resume_data=json.dumps(user_form, ensure_ascii=False),
        interrupt_type=idata.type,
    )

final_output = json.loads(res.data) if res.data else None
```

For streaming resume, use `client.workflows.runs.stream_resume(workflow_id=..., event_id=..., resume_data=..., interrupt_type=...)` (returns `Stream[WorkflowEvent]` sync / `LazyAsyncStream[WorkflowEvent]` async).

## Chatflows (Streaming Only)

Only pass **chatflow IDs** (`workflow_mode="chatflow"`) to `workflows.chat` — passing a regular workflow ID raises HTTP 400 `NewcozeAPIError` even with `raise_on_error=False`. Requires scope `workflows:run`.

```python
from newcoze import ChatEventType, Client, MessageType, SyncHTTPClient, TokenAuth

chatflow_id = "your-published-chatflow-id"

with SyncHTTPClient() as http_client:
    client = Client(
        auth=TokenAuth(token="sk-your-api-key"),
        base_url="http://localhost:8888",
        http_client=http_client,
    )

    # Turn 1: omit conversation_id (or pass None) — server creates a conversation
    conversation_id = None
    for event in client.workflows.chat.stream(workflow_id=chatflow_id, message="Hello, my name is Lin."):
        if event.event == ChatEventType.CONVERSATION_CHAT_CREATED and event.chat:
            conversation_id = event.chat.conversation_id
        elif event.event == ChatEventType.CONVERSATION_MESSAGE_DELTA and event.message:
            if event.message.type in (MessageType.ANSWER, MessageType.UNKNOWN):
                print(event.message.content, end="", flush=True)

    # Turn 2: reuse conversation_id for context memory
    print()
    for event in client.workflows.chat.stream(
        workflow_id=chatflow_id,
        message="What is my name?",
        conversation_id=conversation_id,
    ):
        if event.event == ChatEventType.CONVERSATION_MESSAGE_DELTA and event.message:
            if event.message.type == MessageType.ANSWER:
                print(event.message.content, end="", flush=True)

    # Clear context: keeps conversation_id, generates a new section_id
    cleared = client.workflows.chat.clear(conversation_id=conversation_id, workflow_id=chatflow_id)
    print("\nnew section_id:", cleared.id)
```

- `message` accepts a plain string or a `ChatInputMessage` (e.g. `ChatInputMessage.build_text(...)` or `build_objects(...)` for multimodal).
- Concatenated `conversation.message.delta` contents (`type == "answer"`) equal `conversation.message.completed` content — print only one of them to avoid duplicates. `done` is filtered by the SDK. The assembled `content` may be a JSON string if your chatflow End node outputs structured variables.
- Multi-turn memory requires the chatflow's LLM node to have conversation history enabled on the canvas.

## Knowledge Datasets

```python
from newcoze import Client, RetrievalSetting, SyncHTTPClient, TokenAuth

with SyncHTTPClient() as http_client:
    client = Client(
        auth=TokenAuth(token="sk-your-api-key"),
        base_url="http://localhost:8888",
        http_client=http_client,
    )

    # 1. List datasets (requires datasets:read). Keys of Dataset items include dataset_id, name, latest_version.
    page = client.datasets.list(page_num=1, page_size=20)
    for ds in page.items:
        print(ds.dataset_id, ds.name, ds.source_type, ds.latest_version)

    dataset_id = page.items[0].dataset_id if page.items else "your-dataset-id"

    # 2. List published versions (requires datasets:read). dataset_id may be positional.
    lv = client.datasets.list_versions(dataset_id, page_num=1, page_size=20)
    for v in lv.versions:
        print(v.version, v.release_id, v.doc_count, v.slice_count)

    # 3. Retrieve (requires datasets:retrieve, NOT datasets:read!)
    # Option A: nested RetrievalSetting model
    res = client.datasets.retrieve(
        knowledge_id=dataset_id,  # parameter name is knowledge_id; value is the dataset_id
        query="headphone warranty",
        version="latest",         # or "v1.0.0" or "external"; "draft" is rejected locally with ValueError
        retrieval_setting=RetrievalSetting(top_k=3, score_threshold=0.0),
        search_type="hybrid",     # "hybrid" | "semantic" | "full_text" (or SearchType enum)
        enable_rerank=False,
    )
    print("matched version:", res.version, "count:", len(res.records))
    for rec in res.records:
        print(rec.score, rec.title, rec.content)

    # Option B: convenient top-level kwargs (SDK packs them into retrieval_setting for you)
    res2 = client.datasets.retrieve(
        knowledge_id=dataset_id,
        query="warranty period",
        top_k=3,
        score_threshold=0.2,       # non-zero threshold is intended for semantic search or when rerank is on
        search_type="semantic",
    )
```

Retrieval gotchas:
- **`retrieval_setting` must be a `RetrievalSetting` model instance, never a `dict`**: passing `retrieval_setting={"top_k": 3}` raises `AttributeError: 'dict' object has no attribute 'model_dump'`. If you don't want to import `RetrievalSetting`, use the top-level `top_k=` / `score_threshold=` kwargs instead (these Python SDK kwargs are valid — unlike raw HTTP JSON where top-level `top_k` is ignored). If both are passed, `retrieval_setting` wins and top-level `top_k`/`score_threshold` are ignored.
- `top_k` range is `1..50`, `score_threshold` range is `0..1`. With explicit `search_type="hybrid"` and no rerank, keep `score_threshold=0` (and note hybrid RRF scores are typically around `0.03`).
- Results are returned on `res.records` (each has `.content`, `.score`, `.title`, `.metadata`), along with `res.version` (resolved concrete version such as `"v1.0.0"`), `res.release_id`, `res.manifest_hash`.

## Error Handling

Exception hierarchy (`NewcozeError` is the base class for all SDK-raised exceptions):

```text
NewcozeError
├── NewcozeAPIError          # HTTP non-2xx, non-zero business code (incl. HTTP 200 code=305000002), stream errors
└── NewcozeInvalidEventError # Malformed SSE frames (rare; has .field, .data, .logid)
```

`NewcozeAPIError` attributes:
- `e.code: Optional[int]` — business error code (e.g. `305000002`, `105000xxx`) or HTTP status code (`400`, `401`, `403`, `404`, `429`). Not always equal to HTTP status.
- `e.msg: str` / `e.message: str` (read-only alias of `msg`) — human-readable error message.
- `e.logid: Optional[str]` — trace log ID (from `X-Log-ID` header or body `detail.logid`). Always log this when reporting issues.
- `e.debug_url: Optional[str]` — workflow debug trace URL for run failures.
- `e.response` — lightweight response wrapper (`.logid`), or `None`.

Transport-level failures (connection refused, DNS, `httpx.ReadTimeout`) raise **`httpx.HTTPError` subclasses directly**, not `NewcozeAPIError`:

```python
import httpx
from newcoze import NewcozeAPIError

try:
    # client.workflows.runs.create(...)
    pass
except NewcozeAPIError as e:
    print("API error:", e.code, e.msg, e.logid, e.debug_url)
except httpx.HTTPError as e:
    print("Network/HTTP transport error:", type(e).__name__, str(e))
```

### Stream error behavior (`raise_on_error`)

Default is `raise_on_error=True` on `runs.stream`, `runs.stream_resume`, and `chat.stream` — pass it per stream call:

| Failure stage | Default (`raise_on_error=True`) | `raise_on_error=False` (per stream call) |
| --- | --- | --- |
| **Before stream starts** (invalid key, scope missing, unpublished flow, wrong flow type, bad params) | Raises `NewcozeAPIError` | **Still raises `NewcozeAPIError`** (sync raises at `.stream(...)`; async raises during `async for` or `await stream`). Always wrap in `try/except` regardless! |
| **Inside SSE stream** (`Error` / `error` event, e.g. node failure `305000002`) | Raises `NewcozeAPIError` (`code` e.g. `305000002`, `logid` from `X-Log-ID`) | Yields an error event object instead of raising; stream then ends normally |
| Non-stream methods (`runs.create`, etc.) | Raises `NewcozeAPIError` on non-2xx **or HTTP 200 with `code != 0`** (e.g. `305000002`) | `raise_on_error` is only for stream methods |

With `raise_on_error=False`, note the different error field names on `event.error`:
- Workflow stream (`event.event == WorkflowEventType.ERROR`): `event.error.error_code` (`int`), `event.error.error_message` (`str`), `event.error.debug_url`, `event.error.logid`.
- Chat stream (`event.event == ChatEventType.ERROR`, lowercase `"error"`): `event.error.code` (`int`) and `event.error.msg` (`str`) — **not** `error_code`/`error_message`! (`conversation.chat.failed` is also emitted beforehand as a normal event.)

Local parameter validation errors (e.g. empty `knowledge_id`/`query`, `version="draft"`, `TokenAuth("")`) raise built-in `ValueError` or `AssertionError` without sending an HTTP request.

## Notes on Repository `examples/`

The scripts in `examples/` are not all aligned with current behavior and are not part of the verified test suite — use the examples in this README and the official docs instead. In particular, **`examples/auth_pat.py` is an outdated Personal Access Token example — do not rely on it**: OpenAPI v1 authenticates with workspace API keys (`sk-...`) via `TokenAuth` / `AsyncTokenAuth`.

## License

MIT — see [`LICENSE`](./LICENSE).
