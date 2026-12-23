import warnings
from typing import TYPE_CHECKING, Optional

from newcoze.auth import Auth, SyncAuth
from newcoze.request import AsyncHTTPClient, Requester, SyncHTTPClient
from newcoze.util import remove_url_trailing_slash

if TYPE_CHECKING:
    from .datasets import AsyncDatasetsClient, DatasetsClient
    from .workflows import AsyncWorkflowsClient, WorkflowsClient


def _check_base_url(base_url: str) -> str:
    if not base_url:
        raise ValueError(
            "base_url is required: please set the Newcoze OpenAPI endpoint explicitly, "
            "e.g. base_url='https://your-newcoze-host'"
        )
    return remove_url_trailing_slash(base_url)


class Client(object):
    def __init__(
        self,
        auth: Auth,
        base_url: str,
        http_client: Optional[SyncHTTPClient] = None,
    ):
        self._auth = auth
        self._base_url = _check_base_url(base_url)
        self._requester = Requester(auth=auth, sync_client=http_client)

        self._workflows: Optional[WorkflowsClient] = None
        self._datasets: Optional[DatasetsClient] = None

    @property
    def workflows(self) -> "WorkflowsClient":
        if not self._workflows:
            from .workflows import WorkflowsClient

            self._workflows = WorkflowsClient(self._base_url, self._requester)
        return self._workflows

    @property
    def datasets(self) -> "DatasetsClient":
        if not self._datasets:
            from .datasets import DatasetsClient

            self._datasets = DatasetsClient(self._base_url, self._requester)
        return self._datasets


class AsyncClient(object):
    def __init__(
        self,
        auth: Auth,
        base_url: str,
        http_client: Optional[AsyncHTTPClient] = None,
    ):
        self._auth = auth
        self._base_url = _check_base_url(base_url)
        if isinstance(auth, SyncAuth):
            warnings.warn(
                "Using SyncAuth with AsyncClient is deprecated; prefer AsyncTokenAuth.",
                DeprecationWarning,
                stacklevel=2,
            )

        self._requester = Requester(auth=auth, async_client=http_client)

        self._workflows: Optional[AsyncWorkflowsClient] = None
        self._datasets: Optional[AsyncDatasetsClient] = None

    @property
    def workflows(self) -> "AsyncWorkflowsClient":
        if not self._workflows:
            from .workflows import AsyncWorkflowsClient

            self._workflows = AsyncWorkflowsClient(self._base_url, self._requester)
        return self._workflows

    @property
    def datasets(self) -> "AsyncDatasetsClient":
        if not self._datasets:
            from .datasets import AsyncDatasetsClient

            self._datasets = AsyncDatasetsClient(self._base_url, self._requester)
        return self._datasets
