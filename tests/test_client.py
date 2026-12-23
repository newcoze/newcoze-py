import pytest

from newcoze import AsyncClient, AsyncTokenAuth, Client, TokenAuth

TEST_BASE_URL = "https://api.newcoze.test"


def test_base_url_is_required():
    # base_url has no default: the SDK must not embed any endpoint.
    with pytest.raises(TypeError):
        Client(auth=TokenAuth(token="ncz_token"))  # type: ignore[call-arg]
    with pytest.raises(TypeError):
        AsyncClient(auth=AsyncTokenAuth(token="ncz_token"))  # type: ignore[call-arg]


def test_base_url_must_not_be_empty():
    with pytest.raises(ValueError, match="base_url is required"):
        Client(auth=TokenAuth(token="ncz_token"), base_url="")
    with pytest.raises(ValueError, match="base_url is required"):
        AsyncClient(auth=AsyncTokenAuth(token="ncz_token"), base_url="")


def test_base_url_trailing_slash_is_trimmed():
    client = Client(auth=TokenAuth(token="ncz_token"), base_url=TEST_BASE_URL + "///")
    assert client._base_url == TEST_BASE_URL
