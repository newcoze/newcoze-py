import abc
import asyncio
import warnings
from enum import Enum
from typing import (
    TYPE_CHECKING,
    Any,
    AsyncIterator,
    Callable,
    Coroutine,
    Dict,
    Generic,
    Iterator,
    List,
    Optional,
    SupportsIndex,
    Tuple,
    TypeVar,
    Union,
    cast,
    overload,
)

import httpx
from pydantic import BaseModel, ConfigDict

from newcoze.exception import NewcozeInvalidEventError
from newcoze.log import log_debug

if TYPE_CHECKING:
    from newcoze.request import Requester

T = TypeVar("T")
SyncPage = TypeVar("SyncPage", bound="PagedBase")
AsyncPage = TypeVar("AsyncPage", bound="AsyncPagedBase")


class HTTPResponse(object):
    def __init__(self, raw_response: httpx.Response):
        self._raw_response = raw_response

    @property
    def logid(self) -> Optional[str]:
        if self._raw_response is None:
            return None
        return self._raw_response.headers.get("x-log-id")


class NewcozeModel(BaseModel):
    model_config = ConfigDict(
        protected_namespaces=(),
        arbitrary_types_allowed=True,
    )
    _raw_response: Optional[httpx.Response] = None

    @property
    def response(self) -> HTTPResponse:
        return HTTPResponse(self._raw_response)  # type: ignore

    if TYPE_CHECKING:

        @property
        def logid(self) -> Optional[str]: ...

    else:

        def __getattr__(self, name: str) -> Any:
            if name == "logid":
                return self.response.logid
            return super().__getattr__(name)


class IteratorHTTPResponse(HTTPResponse, Generic[T]):
    def __init__(self, raw_response: httpx.Response, data: Iterator[T]):
        super().__init__(raw_response)
        self.data = data


class AsyncIteratorHTTPResponse(HTTPResponse, Generic[T]):
    def __init__(self, raw_response: httpx.Response, data: AsyncIterator[T]):
        super().__init__(raw_response)
        self.data = data


class ListResponse(Generic[T]):
    """Envelope for endpoints whose `data` field is an array."""

    def __init__(self, raw_response: httpx.Response, data: List[T]):
        self.data = data
        self._raw_response = raw_response

    @property
    def response(self) -> HTTPResponse:
        return HTTPResponse(self._raw_response)

    @property
    def logid(self) -> Optional[str]:
        return self.response.logid

    def __len__(self) -> int:
        return len(self.data)

    def __iter__(self) -> Iterator[T]:
        return iter(self.data)

    @overload
    def __getitem__(self, key: SupportsIndex) -> T: ...

    @overload
    def __getitem__(self, key: slice) -> List[T]: ...

    def __getitem__(self, key: Union[SupportsIndex, slice]) -> Union[T, List[T]]:
        return self.data[key]


class HTTPRequest(NewcozeModel, Generic[T]):
    method: str
    url: str
    params: Optional[dict] = None
    headers: Optional[dict] = None
    json_body: Optional[dict] = None
    is_async: Optional[bool] = None
    stream: bool = False
    data_field: str = "data"
    cast: Optional[Any] = None

    @property
    def as_httpx(self) -> httpx.Request:
        return httpx.Request(
            method=self.method,
            url=self.url,
            params=self.params,
            headers=self.headers,
            json=self.json_body,
        )


class PagedBase(Generic[T], abc.ABC):
    @abc.abstractmethod
    def iter_pages(self: SyncPage) -> Iterator[SyncPage]:
        raise NotImplementedError

    @property
    @abc.abstractmethod
    def items(self) -> List[T]:
        raise NotImplementedError

    @property
    @abc.abstractmethod
    def has_more(self) -> bool:
        raise NotImplementedError

    @property
    @abc.abstractmethod
    def response(self) -> HTTPResponse:
        raise NotImplementedError


class AsyncPagedBase(Generic[T], abc.ABC):
    @abc.abstractmethod
    def iter_pages(self: AsyncPage) -> AsyncIterator[AsyncPage]:
        raise NotImplementedError

    @property
    @abc.abstractmethod
    def items(self) -> List[T]:
        raise NotImplementedError

    @property
    @abc.abstractmethod
    def has_more(self) -> bool:
        raise NotImplementedError

    @property
    @abc.abstractmethod
    def response(self) -> HTTPResponse:
        raise NotImplementedError


class NumberPagedResponse(Generic[T], abc.ABC):
    @abc.abstractmethod
    def get_total(self) -> Optional[int]:
        raise NotImplementedError

    @abc.abstractmethod
    def get_has_more(self) -> Optional[bool]:
        raise NotImplementedError

    @abc.abstractmethod
    def get_items(self) -> List[T]:
        raise NotImplementedError

    @property
    @abc.abstractmethod
    def response(self) -> HTTPResponse:
        raise NotImplementedError


class NumberPaged(PagedBase[T]):
    def __init__(
        self,
        page_num: int,
        page_size: int,
        requestor: "Requester",
        request_maker: Callable[[int, int], HTTPRequest],
    ):
        self.page_num = page_num
        self.page_size = page_size

        self._total = None
        self._has_more = None
        self._items = None
        self._http_response: Optional[HTTPResponse] = None

        self._requestor = requestor
        self._request_maker = request_maker

        self._fetch_page()

    def __iter__(self) -> Iterator[T]:  # type: ignore
        for page in self.iter_pages():
            for item in page.items:
                yield item

    def iter_pages(self) -> Iterator["NumberPaged[T]"]:
        yield self

        page_num = self.page_num
        current_page = self
        while NumberPaged._is_page_has_more(current_page):
            page_num += 1
            current_page = NumberPaged(
                page_num=page_num,
                page_size=self.page_size,
                requestor=self._requestor,
                request_maker=self._request_maker,
            )
            yield current_page

    @property
    def response(self) -> HTTPResponse:
        return self._http_response  # type: ignore

    @property
    def logid(self) -> Optional[str]:
        return self.response.logid if self.response is not None else None

    @property
    def items(self) -> List[T]:
        return self._items or cast(List[T], [])

    @property
    def has_more(self) -> bool:
        return NumberPaged._is_page_has_more(self)

    @property
    def total(self) -> int:
        return self._total or 0

    def _fetch_page(self):
        if self._total is not None or self._has_more is not None:
            return
        request: HTTPRequest = self._request_maker(self.page_num, self.page_size)
        res: NumberPagedResponse[T] = self._requestor.send(request)
        self._total = res.get_total()
        self._has_more = res.get_has_more()
        self._items = res.get_items()
        self._http_response = res.response

    @staticmethod
    def _is_page_has_more(page: "NumberPaged[T]") -> bool:
        if page._has_more is not None:
            return page._has_more
        if page._total is not None:
            return page._total > page.page_num * page.page_size
        if page._items is not None and page._items and len(page._items) >= page.page_size:
            return True

        return False


class AsyncNumberPaged(AsyncPagedBase[T]):
    def __init__(
        self,
        page_num: int,
        page_size: int,
        requestor: "Requester",
        request_maker: Callable[[int, int], Coroutine[None, None, HTTPRequest]],
    ):
        self.page_num = page_num
        self.page_size = page_size

        self._total = None
        self._has_more = None
        self._items = None
        self._raw_response: Optional[httpx.Response] = None

        self._requestor = requestor
        self._request_maker = request_maker

    async def __aiter__(self) -> AsyncIterator[T]:
        async for page in self.iter_pages():
            for item in page.items:
                yield item

    async def iter_pages(self) -> AsyncIterator["AsyncNumberPaged[T]"]:
        yield self

        page_num = self.page_num
        current_page = self
        while AsyncNumberPaged._is_page_has_more(current_page):
            page_num += 1
            page: AsyncNumberPaged[T] = await AsyncNumberPaged.build(
                page_num=page_num,
                page_size=self.page_size,
                requestor=self._requestor,
                request_maker=self._request_maker,
            )
            current_page = page
            yield page

    @property
    def response(self) -> HTTPResponse:
        return HTTPResponse(self._raw_response)  # type: ignore

    @property
    def logid(self) -> Optional[str]:
        return self.response.logid

    @property
    def items(self) -> List[T]:
        return self._items or cast(List[T], [])

    @property
    def has_more(self) -> bool:
        return AsyncNumberPaged._is_page_has_more(self)

    @property
    def total(self) -> int:
        return self._total or 0

    async def _fetch_page(self):
        """

        :rtype: object
        """
        if self._total is not None:
            return
        request = await self._request_maker(self.page_num, self.page_size)
        res: NumberPagedResponse[T] = await self._requestor.asend(request)
        self._total = res.get_total()
        self._has_more = res.get_has_more()
        self._items = res.get_items()
        self._raw_response = res._raw_response

    @staticmethod
    def _is_page_has_more(page: "AsyncNumberPaged[T]") -> bool:
        if page._has_more is not None:
            return page._has_more
        if page._total is not None:
            return page._total > page.page_num * page.page_size
        if page._total is not None and page._items and len(page._items) >= page.page_size:
            return True
        return False

    @staticmethod
    async def build(
        page_num: int,
        page_size: int,
        requestor: "Requester",
        request_maker: Callable[[int, int], Coroutine[None, None, HTTPRequest]],
    ) -> "AsyncNumberPaged[T]":
        page: AsyncNumberPaged[T] = AsyncNumberPaged(
            page_num=page_num,
            page_size=page_size,
            requestor=requestor,
            request_maker=request_maker,
        )
        await page._fetch_page()
        return page


class Stream(Generic[T]):
    def __init__(
        self,
        raw_response: httpx.Response,
        iters: Iterator[str],
        fields: List[str],
        handler: Callable[[Dict[str, str], httpx.Response], Optional[T]],
    ):
        self._iters = iters
        self._fields = fields
        self._handler = handler
        self._raw_response = raw_response

    @property
    def response(self) -> HTTPResponse:
        return HTTPResponse(self._raw_response)

    @property
    def logid(self) -> Optional[str]:
        return self.response.logid

    def __iter__(self):
        while True:
            event_dict = self._extra_event()
            if not event_dict:
                break
            item = self._handler(event_dict, self._raw_response)
            if item:
                yield item

    def __next__(self):
        while True:
            event_dict = self._extra_event()
            if not event_dict:
                raise StopIteration
            item = self._handler(event_dict, self._raw_response)
            if item:
                return item

    def _extra_event(self) -> Optional[Dict[str, str]]:
        data = dict(map(lambda x: (x, ""), self._fields))
        times = 0

        while times < len(data):
            try:
                line = next(self._iters).strip()
            except StopIteration:
                return None
            if line == "" or line.startswith(":"):
                continue
            if "id" not in self._fields and line.startswith("id:"):
                continue

            log_debug("receive event, logid=%s, event=%s", self.response.logid, line)

            field, value = self._extra_field_data(line, data)
            data[field] = value
            times += 1
        return data

    def _extra_field_data(self, line: str, data: Dict[str, str]) -> Tuple[str, str]:
        for field in self._fields:
            if line.startswith(field + ":"):
                if data[field] == "":
                    return field, line[len(field) + 1 :].strip()
                else:
                    raise NewcozeInvalidEventError(field, line, self.response.logid)
        raise NewcozeInvalidEventError("", line, self.response.logid)


class AsyncStream(Generic[T]):
    def __init__(
        self,
        iters: AsyncIterator[str],
        fields: List[str],
        handler: Callable[[Dict[str, str], httpx.Response], Optional[T]],
        raw_response: httpx.Response,
    ):
        self._iters = iters
        self._fields = fields
        self._handler = handler
        self._iterator = self.__stream__()
        self._raw_response = raw_response

    @property
    def response(self) -> HTTPResponse:
        return HTTPResponse(self._raw_response)

    @property
    def logid(self) -> Optional[str]:
        return self.response.logid

    async def __aiter__(self) -> AsyncIterator[T]:
        async for item in self._iterator:
            yield item

    async def __anext__(self) -> T:
        return await self._iterator.__anext__()

    async def __stream__(self) -> AsyncIterator[T]:
        data = self._make_data()
        times = 0

        async for line in self._iters:
            line = line.strip()
            if line == "" or line.startswith(":"):
                continue
            if "id" not in self._fields and line.startswith("id:"):
                continue

            log_debug("async receive event, logid=%s, event=%s", self.response.logid, line)

            field, value = self._extra_field_data(line, data)
            data[field] = value
            times += 1

            if times >= len(self._fields):
                try:
                    event = self._handler(data, self._raw_response)
                    if event:
                        yield event
                except StopAsyncIteration:
                    return
                data = self._make_data()
                times = 0

    def _extra_field_data(self, line: str, data: Dict[str, str]) -> Tuple[str, str]:
        for field in self._fields:
            if line.startswith(field + ":"):
                if data[field] == "":
                    return field, line[len(field) + 1 :].strip()
                else:
                    raise NewcozeInvalidEventError(field, line, self.response.logid)
        raise NewcozeInvalidEventError("", line, self.response.logid)

    def _make_data(self):
        return dict(map(lambda x: (x, ""), self._fields))


class LazyAsyncStream(Generic[T]):
    """Single-consumer async-iterable stream wrapper that lazily opens an
    AsyncStream on first iteration (or when awaited) while exposing `.response`
    and `.logid`.

    Note: Concurrent iteration by multiple consumers on the same instance is
    not supported. If opening the underlying stream fails (e.g. HTTP 502), the
    failure is cached so subsequent awaits/iterations re-raise without
    re-sending non-idempotent POST requests."""

    def __init__(self, opener: Callable[[], Coroutine[Any, Any, AsyncStream[T]]]):
        self._opener = opener
        self._stream: Optional[AsyncStream[T]] = None
        self._lock: Optional[asyncio.Lock] = None
        self._open_error: Optional[BaseException] = None

    async def _ensure_stream(self) -> AsyncStream[T]:
        if self._open_error is not None:
            raise self._open_error.with_traceback(None)
        if self._stream is None:
            if self._lock is None:
                self._lock = asyncio.Lock()
            async with self._lock:
                if self._open_error is not None:
                    raise self._open_error.with_traceback(None)
                if self._stream is None:
                    try:
                        self._stream = await self._opener()
                    except BaseException as exc:
                        self._open_error = exc
                        raise
        return self._stream

    @property
    def response(self) -> Optional[HTTPResponse]:
        return self._stream.response if self._stream is not None else None

    @property
    def logid(self) -> Optional[str]:
        return self._stream.logid if self._stream is not None else None

    async def __aiter__(self) -> AsyncIterator[T]:
        stream = await self._ensure_stream()
        async for item in stream:
            yield item

    async def __anext__(self) -> T:
        stream = await self._ensure_stream()
        return await stream.__anext__()

    def __await__(self):
        return self._ensure_stream().__await__()


class DynamicStrEnum(str, Enum):
    """
    动态字符串枚举基类
    """

    @classmethod
    def _missing_(cls, value):
        # 发出警告
        warnings.warn(f"Unknown {cls.__name__} value: {value}", UserWarning)

        # 创建动态成员
        pseudo_member = str.__new__(cls, value)
        pseudo_member._name_ = f"{value.upper()}".replace(".", "_")
        pseudo_member._value_ = value

        # 标记为动态创建
        pseudo_member._is_dynamic = True

        return pseudo_member

    def __str__(self) -> str:
        return str(self.value)

    @property
    def is_dynamic(self) -> bool:
        """
        检查此枚举成员是否为动态创建的
        """
        return getattr(self, "_is_dynamic", False)
