import httpx
import pytest

from newcoze import NewcozeAPIError
from newcoze.model import NewcozeModel
from newcoze.request import Requester
from tests.test_util import logid_key


class ModelForTest(NewcozeModel):
    id: str


class DebugModelForTest(NewcozeModel):
    debug_url: str
    data: str


@pytest.mark.respx(base_url="https://api.newcoze.test")
class TestRequester:
    def test_code_msg(self, respx_mock):
        respx_mock.post("/api/test").mock(
            httpx.Response(
                200,
                json={"code": 100, "msg": "request failed"},
                headers={logid_key(): "mock-logid"},
            )
        )

        with pytest.raises(NewcozeAPIError, match="code: 100, msg: request failed, logid: mock-logid"):
            Requester().request("post", "https://api.newcoze.test/api/test", False, ModelForTest)

    def test_v1_error_envelope(self, respx_mock):
        # OpenAPI v1 error envelope: {"code": ..., "msg": ..., "detail": {...}}
        respx_mock.post("/api/test").mock(
            httpx.Response(
                200,
                json={
                    "code": 4000,
                    "msg": "Invalid request parameters",
                    "detail": {"logid": "mock-logid"},
                },
                headers={logid_key(): "mock-logid"},
            )
        )

        with pytest.raises(NewcozeAPIError, match="code: 4000, msg: Invalid request parameters, logid: mock-logid"):
            Requester().request("post", "https://api.newcoze.test/api/test", False, ModelForTest)

    def test_debug_url(self, respx_mock):
        respx_mock.post("/api/test").mock(
            httpx.Response(
                200,
                json={
                    "debug_url": "debug_url",
                    "data": "data",
                },
                headers={logid_key(): "mock-logid"},
            )
        )

        Requester().request("post", "https://api.newcoze.test/api/test", False, DebugModelForTest)


@pytest.mark.respx(base_url="https://api.newcoze.test")
@pytest.mark.asyncio
class TestAsyncRequester:
    async def test_code_msg(self, respx_mock):
        respx_mock.post("/api/test").mock(
            httpx.Response(200, json={"code": 100, "msg": "request failed"}, headers={logid_key(): "mock-logid"})
        )

        with pytest.raises(NewcozeAPIError, match="code: 100, msg: request failed, logid: mock-logid"):
            await Requester().arequest("post", "https://api.newcoze.test/api/test", False, ModelForTest)

    async def test_v1_error_envelope(self, respx_mock):
        # OpenAPI v1 error envelope: {"code": ..., "msg": ..., "detail": {...}}
        respx_mock.post("/api/test").mock(
            httpx.Response(
                200,
                json={
                    "code": 4000,
                    "msg": "Invalid request parameters",
                    "detail": {"logid": "mock-logid"},
                },
                headers={logid_key(): "mock-logid"},
            )
        )

        with pytest.raises(NewcozeAPIError, match="code: 4000, msg: Invalid request parameters, logid: mock-logid"):
            await Requester().arequest("post", "https://api.newcoze.test/api/test", False, ModelForTest)

    async def test_debug_url(self, respx_mock):
        respx_mock.post("/api/test").mock(
            httpx.Response(
                200,
                json={
                    "debug_url": "debug_url",
                    "data": "data",
                },
                headers={logid_key(): "mock-logid"},
            )
        )

        await Requester().arequest("post", "https://api.newcoze.test/api/test", False, DebugModelForTest)
