from enum import IntEnum
from typing import Dict, List, Optional

from cozepy.model import AsyncNumberPaged, CozeModel, DynamicStrEnum, HTTPRequest, NumberPaged, NumberPagedResponse
from cozepy.request import Requester
from cozepy.util import remove_none_values, remove_url_trailing_slash


class DatasetFormatType(IntEnum):
    TEXT = 0
    TABLE = 1
    IMAGE = 2


class DatasetStatus(IntEnum):
    ENABLED = 1
    DISABLED = 3


class SearchType(DynamicStrEnum):
    SEMANTIC = "semantic"
    FULL_TEXT = "full_text"
    HYBRID = "hybrid"


class Dataset(CozeModel):
    dataset_id: str
    name: str
    description: str = ""
    format_type: DatasetFormatType = DatasetFormatType.TEXT
    status: DatasetStatus = DatasetStatus.ENABLED
    doc_count: int = 0
    slice_count: int = 0
    created_at: int = 0
    updated_at: int = 0


class RetrievedChunk(CozeModel):
    slice_id: str
    document_id: str
    document_name: str = ""
    dataset_id: str
    content: str
    score: float = 0.0
    extra: Dict[str, str] = {}


class RetrieveDatasetResult(CozeModel):
    chunks: List[RetrievedChunk] = []


class _PrivateListDatasetsData(CozeModel, NumberPagedResponse[Dataset]):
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
        format_type: Optional[DatasetFormatType] = None,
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
                        "format_type": int(format_type) if format_type is not None else None,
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
        dataset_ids: List[str],
        query: str,
        search_type: Optional[SearchType] = None,
        top_k: Optional[int] = None,
        min_score: Optional[float] = None,
        enable_rerank: Optional[bool] = None,
        document_ids: Optional[List[str]] = None,
        **kwargs,
    ) -> RetrieveDatasetResult:
        """POST /v1/datasets/retrieve"""
        url = f"{self._base_url}/v1/datasets/retrieve"
        headers: Optional[dict] = kwargs.get("headers")
        body = remove_none_values(
            {
                "dataset_ids": dataset_ids,
                "query": query,
                "search_type": search_type,
                "top_k": top_k,
                "min_score": min_score,
                "enable_rerank": enable_rerank,
                "document_ids": document_ids,
            }
        )
        return self._requester.request("post", url, False, cast=RetrieveDatasetResult, headers=headers, body=body)


class AsyncDatasetsClient(object):
    def __init__(self, base_url: str, requester: Requester):
        self._base_url = remove_url_trailing_slash(base_url)
        self._requester = requester

    async def list(
        self,
        *,
        name: Optional[str] = None,
        format_type: Optional[DatasetFormatType] = None,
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
                        "format_type": int(format_type) if format_type is not None else None,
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
        dataset_ids: List[str],
        query: str,
        search_type: Optional[SearchType] = None,
        top_k: Optional[int] = None,
        min_score: Optional[float] = None,
        enable_rerank: Optional[bool] = None,
        document_ids: Optional[List[str]] = None,
        **kwargs,
    ) -> RetrieveDatasetResult:
        """POST /v1/datasets/retrieve"""
        url = f"{self._base_url}/v1/datasets/retrieve"
        headers: Optional[dict] = kwargs.get("headers")
        body = remove_none_values(
            {
                "dataset_ids": dataset_ids,
                "query": query,
                "search_type": search_type,
                "top_k": top_k,
                "min_score": min_score,
                "enable_rerank": enable_rerank,
                "document_ids": document_ids,
            }
        )
        return await self._requester.arequest(
            "post", url, False, cast=RetrieveDatasetResult, headers=headers, body=body
        )
