from typing import (
    TYPE_CHECKING,
    Any,
    Dict,
    List,
    Optional,
    Tuple,
    Type,
    TypeVar,
    Union,
    get_args,
    overload,
)

import httpx
from httpx import Response
from pydantic import BaseModel, ValidationError
from typing_extensions import Literal

from newcoze.config import DEFAULT_CONNECTION_LIMITS, DEFAULT_TIMEOUT
from newcoze.exception import NewcozeAPIError
from newcoze.log import log_debug, log_warning
from newcoze.model import (
    AsyncIteratorHTTPResponse,
    HTTPRequest,
    IteratorHTTPResponse,
    ListResponse,
)
from newcoze.version import newcoze_client_user_agent, user_agent

if TYPE_CHECKING:
    from newcoze.auth import Auth

T = TypeVar("T", bound=BaseModel)


class SyncHTTPClient(httpx.Client):
    def __init__(self, **kwargs):
        kwargs.setdefault("timeout", DEFAULT_TIMEOUT)
        kwargs.setdefault("limits", DEFAULT_CONNECTION_LIMITS)
        kwargs.setdefault("follow_redirects", True)
        super().__init__(**kwargs)


class AsyncHTTPClient(httpx.AsyncClient):
    def __init__(self, **kwargs):
        kwargs.setdefault("timeout", DEFAULT_TIMEOUT)
        kwargs.setdefault("limits", DEFAULT_CONNECTION_LIMITS)
        kwargs.setdefault("follow_redirects", True)
        super().__init__(**kwargs)


class Requester(object):
    """
    http request helper class.
    """

    def __init__(
        self,
        auth: Optional["Auth"] = None,
        sync_client: Optional[SyncHTTPClient] = None,
        async_client: Optional[AsyncHTTPClient] = None,
    ):
        self._auth = auth
        self._sync_client = sync_client
        self._async_client = async_client

    def auth_header(self, headers: dict):
        if self._auth:
            self._auth.authentication(headers)

    async def async_auth_header(self, headers: dict):
        if self._auth:
            await self._auth.aauthentication(headers)

    def make_request(
        self,
        method: str,
        url: str,
        params: Optional[dict] = None,
        headers: Optional[dict] = None,
        json: Optional[dict] = None,
        cast: Union[Type[T], List[Type[T]], Type[ListResponse[T]], None] = None,
        data_field: str = "data",
        stream: bool = False,
    ) -> HTTPRequest:
        if headers is None:
            headers = {}
        headers["User-Agent"] = user_agent()
        headers["X-Newcoze-Client-User-Agent"] = newcoze_client_user_agent()
        if self._auth:
            self._auth.authentication(headers)

        log_debug(
            "request %s#%s sending, params=%s, json=%s, stream=%s, async=%s",
            method,
            url,
            params,
            json,
            stream,
            False,
        )

        return HTTPRequest(
            method=method,
            url=url,
            params=params,
            headers=headers,
            json_body=json,
            is_async=False,
            stream=stream,
            data_field=data_field,
            cast=cast,
        )

    async def amake_request(
        self,
        method: str,
        url: str,
        params: Optional[dict] = None,
        headers: Optional[dict] = None,
        json: Optional[dict] = None,
        cast: Union[Type[T], List[Type[T]], Type[ListResponse[T]], None] = None,
        data_field: str = "data",
        stream: bool = False,
    ) -> HTTPRequest:
        if headers is None:
            headers = {}
        headers["User-Agent"] = user_agent()
        headers["X-Newcoze-Client-User-Agent"] = newcoze_client_user_agent()

        if self._auth:
            await self._auth.aauthentication(headers)

        log_debug(
            "request %s#%s sending, params=%s, json=%s, stream=%s, async=%s",
            method,
            url,
            params,
            json,
            stream,
            True,
        )

        return HTTPRequest(
            method=method,
            url=url,
            params=params,
            headers=headers,
            json_body=json,
            is_async=True,
            stream=stream,
            data_field=data_field,
            cast=cast,
        )

    @overload
    def request(
        self,
        method: str,
        url: str,
        stream: Literal[True],
        cast: None,
        params: dict = ...,
        headers: Optional[dict] = ...,
        body: dict = ...,
        data_field: str = ...,
    ) -> IteratorHTTPResponse[str]: ...

    @overload
    def request(
        self,
        method: str,
        url: str,
        stream: Literal[False],
        cast: None,
        params: dict = ...,
        headers: Optional[dict] = ...,
        body: dict = ...,
        data_field: str = ...,
    ) -> None: ...

    def request(
        self,
        method: str,
        url: str,
        stream: Literal[True, False],
        cast: Union[Type[T], List[Type[T]], Type[ListResponse[T]], None],
        params: Optional[dict] = None,
        headers: Optional[dict] = None,
        body: Optional[dict] = None,
        data_field: str = "data",
    ) -> Union[T, List[T], ListResponse[T], IteratorHTTPResponse[str], None]:
        method = method.upper()

        request = self.make_request(
            method,
            url,
            params=params,
            headers=headers,
            json=body,
            cast=cast,
            data_field=data_field,
            stream=stream,
        )

        return self.send(request)

    @overload
    async def arequest(
        self,
        method: str,
        url: str,
        stream: Literal[False],
        cast: None,
        params: Optional[dict] = ...,
        headers: Optional[dict] = ...,
        body: Optional[dict] = ...,
        data_field: str = ...,
    ) -> None: ...

    @overload
    async def arequest(
        self,
        method: str,
        url: str,
        stream: Literal[True],
        cast: None,
        params: Optional[dict] = ...,
        headers: Optional[dict] = ...,
        body: Optional[dict] = ...,
        data_field: str = ...,
    ) -> AsyncIteratorHTTPResponse[str]: ...

    async def arequest(
        self,
        method: str,
        url: str,
        stream: Literal[True, False],
        cast: Union[Type[T], List[Type[T]], Type[ListResponse[T]], None],
        params: Optional[dict] = None,
        headers: Optional[dict] = None,
        body: Optional[dict] = None,
        data_field: str = "data",
    ) -> Union[T, List[T], ListResponse[T], AsyncIteratorHTTPResponse[str], None]:
        method = method.upper()
        request = await self.amake_request(
            method,
            url,
            params=params,
            headers=headers,
            json=body,
            cast=cast,
            data_field=data_field,
            stream=stream,
        )

        return await self.asend(request)

    def send(
        self,
        request: HTTPRequest,
    ) -> Union[T, List[T], ListResponse[T], IteratorHTTPResponse[str], None]:
        return self._parse_response(
            method=request.method,
            url=request.url,
            response=self.sync_client.send(request.as_httpx, stream=request.stream),
            cast=request.cast,
            stream=request.stream,
            data_field=request.data_field,
        )

    async def asend(
        self,
        request: HTTPRequest,
    ) -> Union[T, List[T], ListResponse[T], AsyncIteratorHTTPResponse[str], None]:
        return await self._aparse_response(
            method=request.method,
            url=request.url,
            response=await self.async_client.send(request.as_httpx, stream=request.stream),
            cast=request.cast,
            stream=request.stream,
            data_field=request.data_field,
        )

    @property
    def sync_client(self) -> "SyncHTTPClient":
        if self._sync_client is None:
            self._sync_client = SyncHTTPClient()
        return self._sync_client

    @property
    def async_client(self) -> "AsyncHTTPClient":
        if self._async_client is None:
            self._async_client = AsyncHTTPClient()
        return self._async_client

    def _parse_response(
        self,
        method: str,
        url: str,
        response: httpx.Response,
        cast: Union[Type[T], List[Type[T]], Type[ListResponse[T]], None],
        stream: bool = False,
        data_field: str = "data",
    ) -> Union[T, List[T], ListResponse[T], IteratorHTTPResponse[str], None]:
        # application/json
        # text/event-stream
        resp_content_type = response.headers.get("content-type")
        if resp_content_type:
            resp_content_type = resp_content_type.lower()
        logid = response.headers.get("x-log-id")
        is_non_2xx = not (200 <= response.status_code < 300)
        if not is_non_2xx and stream and "event-stream" in (resp_content_type or ""):
            return IteratorHTTPResponse(response, response.iter_lines())

        code, msg, debug_url, data, body_logid = self._parse_requests_code_msg(method, url, response, data_field)
        logid = logid or body_logid

        if is_non_2xx or (code is not None and code != 0) or (code is None and msg != ""):
            err_code = code
            if is_non_2xx and not err_code:
                err_code = response.status_code
            err_msg = msg if msg != "" else (response.text or f"http status code: {response.status_code}")
            log_warning("request %s#%s failed, logid=%s, code=%s, msg=%s", method, url, logid, err_code, err_msg)
            raise NewcozeAPIError(err_code, err_msg, logid, debug_url, raw_response=response)
        if isinstance(cast, List):
            if not isinstance(data, list):
                raise NewcozeAPIError(
                    response.status_code,
                    f"unexpected response body: expected list, got {type(data).__name__}",
                    logid,
                    debug_url,
                    raw_response=response,
                )
            item_cast = cast[0]
            try:
                return [item_cast.model_validate(item) for item in data]
            except ValidationError as e:
                raise NewcozeAPIError(
                    response.status_code,
                    f"invalid response payload: {e}",
                    logid,
                    debug_url,
                    raw_response=response,
                ) from e
        elif hasattr(cast, "__origin__") and cast.__origin__ is ListResponse:  # type: ignore
            if not isinstance(data, list):
                raise NewcozeAPIError(
                    response.status_code,
                    f"unexpected response body: expected list, got {type(data).__name__}",
                    logid,
                    debug_url,
                    raw_response=response,
                )
            item_cast = get_args(cast)[0]
            try:
                items = [item_cast.model_validate(item) for item in data]
            except ValidationError as e:
                raise NewcozeAPIError(
                    response.status_code,
                    f"invalid response payload: {e}",
                    logid,
                    debug_url,
                    raw_response=response,
                ) from e
            return ListResponse(response, items)
        else:
            if cast is None:
                return None

            if data is None:
                if code is None:
                    raise NewcozeAPIError(
                        response.status_code,
                        "unexpected response body: null",
                        logid,
                        debug_url,
                        raw_response=response,
                    )
                try:
                    res = cast()  # type: ignore
                except ValidationError as e:
                    raise NewcozeAPIError(
                        response.status_code,
                        f"invalid response payload: {e}",
                        logid,
                        debug_url,
                        raw_response=response,
                    ) from e
            elif not isinstance(data, dict):
                raise NewcozeAPIError(
                    response.status_code,
                    f"unexpected response body: expected object, got {type(data).__name__}",
                    logid,
                    debug_url,
                    raw_response=response,
                )
            else:
                try:
                    res = cast.model_validate(data)  # type: ignore
                except ValidationError as e:
                    raise NewcozeAPIError(
                        response.status_code,
                        f"invalid response payload: {e}",
                        logid,
                        debug_url,
                        raw_response=response,
                    ) from e
            if hasattr(res, "_raw_response"):
                res._raw_response = response  # type: ignore
            return res  # type: ignore

    async def _aparse_response(
        self,
        method: str,
        url: str,
        response: httpx.Response,
        cast: Union[Type[T], List[Type[T]], Type[ListResponse[T]], None],
        stream: bool = False,
        data_field: str = "data",
    ) -> Union[T, List[T], ListResponse[T], AsyncIteratorHTTPResponse[str], None]:
        # application/json
        # text/event-stream
        resp_content_type = response.headers.get("content-type")
        if resp_content_type:
            resp_content_type = resp_content_type.lower()
        logid = response.headers.get("x-log-id")
        is_non_2xx = not (200 <= response.status_code < 300)
        if not is_non_2xx and stream and "event-stream" in (resp_content_type or ""):
            return AsyncIteratorHTTPResponse(response, response.aiter_lines())

        code, msg, debug_url, data, body_logid = await self._aparse_requests_code_msg(
            method, url, response, data_field
        )
        logid = logid or body_logid

        if is_non_2xx or (code is not None and code != 0) or (code is None and msg != ""):
            err_code = code
            if is_non_2xx and not err_code:
                err_code = response.status_code
            err_msg = msg if msg != "" else (response.text or f"http status code: {response.status_code}")
            log_warning("request %s#%s failed, logid=%s, code=%s, msg=%s", method, url, logid, err_code, err_msg)
            raise NewcozeAPIError(err_code, err_msg, logid, debug_url, raw_response=response)
        if isinstance(cast, List):
            if not isinstance(data, list):
                raise NewcozeAPIError(
                    response.status_code,
                    f"unexpected response body: expected list, got {type(data).__name__}",
                    logid,
                    debug_url,
                    raw_response=response,
                )
            item_cast = cast[0]
            try:
                return [item_cast.model_validate(item) for item in data]
            except ValidationError as e:
                raise NewcozeAPIError(
                    response.status_code,
                    f"invalid response payload: {e}",
                    logid,
                    debug_url,
                    raw_response=response,
                ) from e
        elif hasattr(cast, "__origin__") and cast.__origin__ is ListResponse:  # type: ignore
            if not isinstance(data, list):
                raise NewcozeAPIError(
                    response.status_code,
                    f"unexpected response body: expected list, got {type(data).__name__}",
                    logid,
                    debug_url,
                    raw_response=response,
                )
            item_cast = get_args(cast)[0]
            try:
                items = [item_cast.model_validate(item) for item in data]
            except ValidationError as e:
                raise NewcozeAPIError(
                    response.status_code,
                    f"invalid response payload: {e}",
                    logid,
                    debug_url,
                    raw_response=response,
                ) from e
            return ListResponse(response, items)
        else:
            if cast is None:
                return None

            if data is None:
                if code is None:
                    raise NewcozeAPIError(
                        response.status_code,
                        "unexpected response body: null",
                        logid,
                        debug_url,
                        raw_response=response,
                    )
                try:
                    res = cast()  # type: ignore
                except ValidationError as e:
                    raise NewcozeAPIError(
                        response.status_code,
                        f"invalid response payload: {e}",
                        logid,
                        debug_url,
                        raw_response=response,
                    ) from e
            elif not isinstance(data, dict):
                raise NewcozeAPIError(
                    response.status_code,
                    f"unexpected response body: expected object, got {type(data).__name__}",
                    logid,
                    debug_url,
                    raw_response=response,
                )
            else:
                try:
                    res = cast.model_validate(data)  # type: ignore
                except ValidationError as e:
                    raise NewcozeAPIError(
                        response.status_code,
                        f"invalid response payload: {e}",
                        logid,
                        debug_url,
                        raw_response=response,
                    ) from e
            if hasattr(res, "_raw_response"):
                res._raw_response = response  # type: ignore
            return res  # type: ignore

    @staticmethod
    def _detail_logid(body: Any) -> Optional[str]:
        if not isinstance(body, dict):
            return None
        detail = body.get("detail")
        if isinstance(detail, dict) and detail.get("logid"):
            return detail["logid"]
        return body.get("logid") or None

    def _parse_requests_code_msg(
        self, method: str, url: str, response: Response, data_field: str = "data"
    ) -> Tuple[Optional[int], str, Optional[str], Any, Optional[str]]:
        try:
            response.read()
            body = response.json()
            logid = response.headers.get("x-log-id") or self._detail_logid(body)
            log_debug("request %s#%s responding, logid=%s, data=%s", method, url, logid, body)
        except Exception as e:  # noqa: E722
            raise NewcozeAPIError(
                response.status_code,
                response.text or f"http status code: {response.status_code}",
                response.headers.get("x-log-id"),
                raw_response=response,
            ) from e
        code, msg, debug_url, data = self._format_requests_code_msg(method, url, body, data_field)
        return code, msg, debug_url, data, logid

    async def _aparse_requests_code_msg(
        self, method: str, url: str, response: Response, data_field: str = "data"
    ) -> Tuple[Optional[int], str, Optional[str], Any, Optional[str]]:
        try:
            await response.aread()
            body = response.json()
            logid = response.headers.get("x-log-id") or self._detail_logid(body)
            log_debug("request %s#%s responding, logid=%s, data=%s", method, url, logid, body)
        except Exception as e:  # noqa: E722
            raise NewcozeAPIError(
                response.status_code,
                response.text or f"http status code: {response.status_code}",
                response.headers.get("x-log-id"),
                raw_response=response,
            ) from e
        code, msg, debug_url, data = self._format_requests_code_msg(method, url, body, data_field)
        return code, msg, debug_url, data, logid

    def _format_requests_code_msg(
        self,
        method: str,
        url: str,
        body: Any,
        data_field: str = "data",
    ) -> Tuple[Optional[int], str, Optional[str], Any]:
        if not isinstance(body, dict):
            return None, "", None, body
        debug_url = body.get("debug_url")
        raw_code = body.get("code")
        parsed_code: Optional[int] = None
        if isinstance(raw_code, bool):
            parsed_code = None
        elif isinstance(raw_code, int):
            parsed_code = raw_code
        elif isinstance(raw_code, str) and raw_code.strip():
            try:
                parsed_code = int(raw_code.strip())
            except ValueError:
                parsed_code = None
        raw_msg = body.get("msg") or body.get("message") or ""
        msg = str(raw_msg) if raw_msg else ""
        if "code" in body and raw_code is not None and parsed_code is None:
            return None, msg or f"invalid response code: {raw_code!r}", debug_url, body.get(data_field)
        if parsed_code is not None and parsed_code != 0:
            return parsed_code, msg, debug_url, body.get(data_field)
        if data_field in body or "debug_url" in body:
            if "debug_url" in body or "execute_id" in body:
                return (
                    0,
                    "",
                    debug_url,
                    {
                        "data": body.get(data_field),
                        "debug_url": debug_url or "",
                        "execute_id": body.get("execute_id") or None,
                        "usage": body.get("usage") or None,
                        "interrupt_data": body.get("interrupt_data") or None,
                    },
                )
            return 0, "", debug_url, body[data_field]
        if data_field == "data.data" and isinstance(body.get("data"), dict) and "data" in body["data"]:
            return 0, "", debug_url, body["data"]["data"]
        if parsed_code is None and msg:
            return None, msg, debug_url, body
        return 0, "", debug_url, body
