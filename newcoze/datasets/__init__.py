from typing import Any, Dict, List, Optional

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
    source_type: int = 0
    latest_version: str = ""
    latest_release_id: str = ""
    doc_count: int = 0
    slice_count: int = 0


class RetrievalSetting(NewcozeModel):
    top_k: Optional[int] = None
    score_threshold: Optional[float] = None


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
    has_more: bool = False


class RetrievedRecord(NewcozeModel):
    content: str
    score: float = 0.0
    title: str = ""
    metadata: Dict[str, Any] = Field(default_factory=dict)


class RetrieveDatasetResult(NewcozeModel):
    records: List[RetrievedRecord] = Field(default_factory=list)
    knowledge_id: str = ""
    version: str = ""
    release_id: str = ""
    manifest_hash: str = ""


class _PrivateListDatasetsData(NewcozeModel, NumberPagedResponse[Dataset]):
    total_count: int
    has_more: Optional[bool] = None
    dataset_list: List[Dataset]

    def get_total(self) -> Optional[int]:
        return self.total_count

    def get_has_more(self) -> Optional[bool]:
        return self.has_more

    def get_items(self) -> List[Dataset]:
        return self.dataset_list


def _build_retrieval_body(
    knowledge_id: str,
    query: str,
    version: Optional[str] = None,
    top_k: Optional[int] = None,
    score_threshold: Optional[float] = None,
    retrieval_setting: Optional[RetrievalSetting] = None,
    search_type: Optional[SearchType] = None,
    enable_rerank: Optional[bool] = None,
) -> Dict[str, Any]:
    kid = str(knowledge_id or "").strip()
    if not kid:
        raise ValueError("knowledge_id is required")
    q = str(query or "").strip()
    if not q:
        raise ValueError("query is required")
    if version is not None and str(version).strip() == "draft":
        raise ValueError("version 'draft' is not allowed in OpenAPI retrieval")
    rs_dict: Optional[Dict[str, Any]] = None
    if retrieval_setting is not None:
        rs_dict = remove_none_values(retrieval_setting.model_dump(exclude_none=True))
    elif top_k is not None or score_threshold is not None:
        rs_dict = remove_none_values({"top_k": top_k, "score_threshold": score_threshold})
    return remove_none_values(
        {
            "knowledge_id": kid,
            "version": str(version).strip() if version is not None and str(version).strip() else None,
            "query": q,
            "retrieval_setting": rs_dict if rs_dict else None,
            "search_type": search_type,
            "enable_rerank": enable_rerank,
        }
    )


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
        knowledge_id: str,
        query: str,
        version: Optional[str] = None,
        top_k: Optional[int] = None,
        score_threshold: Optional[float] = None,
        retrieval_setting: Optional[RetrievalSetting] = None,
        search_type: Optional[SearchType] = None,
        enable_rerank: Optional[bool] = None,
        **kwargs,
    ) -> RetrieveDatasetResult:
        """POST /v1/datasets/retrieval (Dify External Knowledge API + Version)"""
        body = _build_retrieval_body(
            knowledge_id=knowledge_id,
            query=query,
            version=version,
            top_k=top_k,
            score_threshold=score_threshold,
            retrieval_setting=retrieval_setting,
            search_type=search_type,
            enable_rerank=enable_rerank,
        )
        url = f"{self._base_url}/v1/datasets/retrieval"
        headers: Optional[dict] = kwargs.get("headers")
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
        knowledge_id: str,
        query: str,
        version: Optional[str] = None,
        top_k: Optional[int] = None,
        score_threshold: Optional[float] = None,
        retrieval_setting: Optional[RetrievalSetting] = None,
        search_type: Optional[SearchType] = None,
        enable_rerank: Optional[bool] = None,
        **kwargs,
    ) -> RetrieveDatasetResult:
        """POST /v1/datasets/retrieval (Dify External Knowledge API + Version)"""
        body = _build_retrieval_body(
            knowledge_id=knowledge_id,
            query=query,
            version=version,
            top_k=top_k,
            score_threshold=score_threshold,
            retrieval_setting=retrieval_setting,
            search_type=search_type,
            enable_rerank=enable_rerank,
        )
        url = f"{self._base_url}/v1/datasets/retrieval"
        headers: Optional[dict] = kwargs.get("headers")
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
