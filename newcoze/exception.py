from typing import TYPE_CHECKING, Optional

if TYPE_CHECKING:
    import httpx

    from newcoze.model import HTTPResponse


class NewcozeError(Exception):
    """
    base class for all newcoze errors
    """

    pass


class NewcozeAPIError(NewcozeError):
    def __init__(
        self,
        code: Optional[int] = None,
        msg: str = "",
        logid: Optional[str] = None,
        debug_url: Optional[str] = None,
        raw_response: Optional["httpx.Response"] = None,
    ):
        self._raw_response = raw_response
        if not logid and raw_response is not None:
            logid = raw_response.headers.get("x-log-id")
        self.code = code
        self.msg = msg
        self.logid = logid
        self.debug_url = debug_url
        if code is not None and code != 0:
            if self.debug_url:
                super().__init__(f"code: {code}, msg: {msg}, logid: {logid}, debug_url: {self.debug_url}")
            else:
                super().__init__(f"code: {code}, msg: {msg}, logid: {logid}")
        else:
            if self.debug_url:
                super().__init__(f"msg: {msg}, logid: {logid}, debug_url: {self.debug_url}")
            else:
                super().__init__(f"msg: {msg}, logid: {logid}")

    @property
    def message(self) -> str:
        return self.msg

    @property
    def response(self) -> Optional["HTTPResponse"]:
        if self._raw_response is None:
            return None
        from newcoze.model import HTTPResponse

        return HTTPResponse(self._raw_response)


class NewcozeInvalidEventError(NewcozeError):
    def __init__(self, field: str = "", data: str = "", logid: str = ""):
        self.field = field
        self.data = data
        self.logid = logid
        if field:
            super().__init__(f"invalid event, field: {field}, data: {data}, logid: {logid}")
        else:
            super().__init__(f"invalid event, data: {data}, logid: {logid}")
