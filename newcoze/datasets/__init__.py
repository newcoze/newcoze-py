from typing import Dict, List, Optional, Union

from pydantic import Field

from newcoze.model import AsyncNumberPaged, NewcozeModel, DynamicStrEnum, HTTPRequest, NumberPaged, NumberPagedResponse
from newcoze.request import Requester
from newcoze.util import remove_none_values, remove_url_trailing_slash


class SearchType(DynamicStrEnum):
    SEMANTIC = "semantic"
    FULL_TEXT = "full_text"
    HYBRID = "hybrid"


class Dataset(NewcozeModel):
    dataset_id: str
    name: str
    description: str = ""
    icon_uri: str = ""
    latest_version: str = ""
    latest_release_id: str = ""
    doc_count: int = 0
    slice_count: int = 0


class DatasetRef(NewcozeModel):
    dataset_id: str
    version: Optional[str] = None


class ResolvedDataset(NewcozeModel):
    dataset_id: str
    version: str = ""
    release_id: str = ""
    manifest_hash: str = ""


class DatasetVersion(NewcozeModel):
    dataset_id: str
    version: str
    release_id: str = ""
    doc_count: int = 0
    slice_count: int = 0
    manifest_hash: str = ""
    published_at: int = 0


class ListDatasetVersionsData(NewcozeModel):
    versions: List[DatasetVersion] = Field(default_factory=list)
    total_count: int = 0


class RetrievedChunk(NewcozeModel):
    slice_id: str
    document_id: str
    document_name: str = ""
    dataset_id: str
    content: str
    context_content: str = ""
    score: float = 0.0
    version: str = ""
    release_id: str = ""
    manifest_hash: str = ""
    extra: Dict[str, str] = {}


class RetrieveDatasetResult(NewcozeModel):
    chunks: List[RetrievedChunk] = []
    resolved: Optional[List[ResolvedDataset]] = None


class _PrivateListDatasetsData(NewcozeModel, NumberPagedResponse[Dataset]):
    total_count: int
    dataset_list: List[Dataset]

    def get_total(self) -> Optional[int]:
        return self.total_count

    def get_has_more(self) -> Optional[bool]:
        return None

    def get_items(self) -> List[Dataset]:
        return self.dataset_list


class DatasetsClient(object):
    def __init__(self, base_url: str, requester: Requester):
        self._base_url = remove_url_trailing_slash(base_url)
        self._requester = requester

    def list(
        self,
        *,
        name: Optional[str] = None,
        page_num: int = 1,
        page_size: int = 20,
        **kwargs,
    ) -> NumberPaged[Dataset]:
        """GET /v1/datasets"""
        url = f"{self._base_url}/v1/datasets"
        headers: Optional[dict] = kwargs.get("headers")

        def request_maker(i_page_num: int, i_page_size: int) -> HTTPRequest:
            return self._requester.make_request(
                "GET",
                url,
                headers=headers,
                params=remove_none_values(
                    {
                        "name": name,
                        "page_size": i_page_size,
                        "page_num": i_page_num,
                    }
                ),
                cast=_PrivateListDatasetsData,
                stream=False,
            )

        return NumberPaged(
            page_num=page_num,
            page_size=page_size,
            requestor=self._requester,
            request_maker=request_maker,
        )

    def retrieve(
        self,
        *,
        datasets: List[Union[DatasetRef, dict]],
        query: str,
        search_type: Optional[SearchType] = None,
        top_k: Optional[int] = None,
        min_score: Optional[float] = None,
        enable_rerank: Optional[bool] = None,
        **kwargs,
    ) -> RetrieveDatasetResult:
        """POST /v1/datasets/retrieve"""
        if not datasets:
            raise ValueError("datasets is required and dataset_ids is no longer supported")
        normalized_datasets = [
            d.model_dump(exclude_none=True)
            if isinstance(d, DatasetRef)
            else DatasetRef(**d).model_dump(exclude_none=True)
            for d in datasets
        ]
        url = f"{self._base_url}/v1/datasets/retrieve"
        headers: Optional[dict] = kwargs.get("headers")
        body = remove_none_values(
            {
                "datasets": normalized_datasets,
                "query": query,
                "search_type": search_type,
                "top_k": top_k,
                "min_score": min_score,
                "enable_rerank": enable_rerank,
            }
        )
        return self._requester.request("post", url, False, cast=RetrieveDatasetResult, headers=headers, body=body)

    def list_versions(
        self,
        dataset_id: str,
        *,
        page_num: int = 1,
        page_size: int = 20,
        **kwargs,
    ) -> ListDatasetVersionsData:
        """GET /v1/datasets/{dataset_id}/versions (only active versions)"""
        dataset_id = str(dataset_id).strip()
        if not dataset_id.isdigit():
            raise ValueError("dataset_id must be a numeric string")
        url = f"{self._base_url}/v1/datasets/{dataset_id}/versions"
        return self._requester.request(
            "get",
            url,
            False,
            cast=ListDatasetVersionsData,
            params=remove_none_values({"page_num": page_num, "page_size": page_size}),
            headers=kwargs.get("headers"),
        )


class AsyncDatasetsClient(object):
    def __init__(self, base_url: str, requester: Requester):
        self._base_url = remove_url_trailing_slash(base_url)
        self._requester = requester

    async def list(
        self,
        *,
        name: Optional[str] = None,
        page_num: int = 1,
        page_size: int = 20,
        **kwargs,
    ) -> AsyncNumberPaged[Dataset]:
        """GET /v1/datasets"""
        url = f"{self._base_url}/v1/datasets"
        headers: Optional[dict] = kwargs.get("headers")

        async def request_maker(i_page_num: int, i_page_size: int) -> HTTPRequest:
            return await self._requester.amake_request(
                "GET",
                url,
                headers=headers,
                params=remove_none_values(
                    {
                        "name": name,
                        "page_size": i_page_size,
                        "page_num": i_page_num,
                    }
                ),
                cast=_PrivateListDatasetsData,
                stream=False,
            )

        return await AsyncNumberPaged.build(
            page_num=page_num,
            page_size=page_size,
            requestor=self._requester,
            request_maker=request_maker,
        )

    async def retrieve(
        self,
        *,
        datasets: List[Union[DatasetRef, dict]],
        query: str,
        search_type: Optional[SearchType] = None,
        top_k: Optional[int] = None,
        min_score: Optional[float] = None,
        enable_rerank: Optional[bool] = None,
        **kwargs,
    ) -> RetrieveDatasetResult:
        """POST /v1/datasets/retrieve"""
        if not datasets:
            raise ValueError("datasets is required and dataset_ids is no longer supported")
        normalized_datasets = [
            d.model_dump(exclude_none=True)
            if isinstance(d, DatasetRef)
            else DatasetRef(**d).model_dump(exclude_none=True)
            for d in datasets
        ]
        url = f"{self._base_url}/v1/datasets/retrieve"
        headers: Optional[dict] = kwargs.get("headers")
        body = remove_none_values(
            {
                "datasets": normalized_datasets,
                "query": query,
                "search_type": search_type,
                "top_k": top_k,
                "min_score": min_score,
                "enable_rerank": enable_rerank,
            }
        )
        return await self._requester.arequest(
            "post", url, False, cast=RetrieveDatasetResult, headers=headers, body=body
        )

    async def list_versions(
        self,
        dataset_id: str,
        *,
        page_num: int = 1,
        page_size: int = 20,
        **kwargs,
    ) -> ListDatasetVersionsData:
        """GET /v1/datasets/{dataset_id}/versions (only active versions)"""
        dataset_id = str(dataset_id).strip()
        if not dataset_id.isdigit():
            raise ValueError("dataset_id must be a numeric string")
        url = f"{self._base_url}/v1/datasets/{dataset_id}/versions"
        return await self._requester.arequest(
            "get",
            url,
            False,
            cast=ListDatasetVersionsData,
            params=remove_none_values({"page_num": page_num, "page_size": page_size}),
            headers=kwargs.get("headers"),
        )
