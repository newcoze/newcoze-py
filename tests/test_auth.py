import pytest

from newcoze import AsyncTokenAuth, TokenAuth


class TestAuth:
    def test_token_auth(self):
        auth = TokenAuth("ncz_test_key")
        assert auth.token_type == "Bearer"
        assert auth.token == "ncz_test_key"
        headers = {}
        auth.authentication(headers)
        assert headers["Authorization"] == "Bearer ncz_test_key"

    @pytest.mark.asyncio
    async def test_async_token_auth(self):
        auth = AsyncTokenAuth("ncz_test_key")
        assert auth.token_type == "Bearer"
        assert await auth.atoken == "ncz_test_key"
        headers = {}
        await auth.aauthentication(headers)
        assert headers["Authorization"] == "Bearer ncz_test_key"
