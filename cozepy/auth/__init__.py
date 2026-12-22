import abc


class Auth(abc.ABC):
    """Base class for authentication providers."""

    @property
    @abc.abstractmethod
    def token_type(self) -> str:
        """Authorization scheme (e.g. Bearer)."""

    @property
    @abc.abstractmethod
    def token(self) -> str:
        """Access token for synchronous requests."""

    @property
    @abc.abstractmethod
    async def atoken(self) -> str:
        """Access token for asynchronous requests."""

    def authentication(self, headers: dict) -> None:
        headers["Authorization"] = f"{self.token_type} {self.token}"

    async def aauthentication(self, headers: dict) -> None:
        headers["Authorization"] = f"{self.token_type} {await self.atoken}"


class SyncAuth(Auth, abc.ABC):
    @property
    async def atoken(self) -> str:
        return self.token


class AsyncAuth(Auth, abc.ABC):
    @property
    def token(self) -> str:
        return ""


class TokenAuth(SyncAuth):
    """Fixed space-bound API key authentication."""

    def __init__(self, token: str):
        assert isinstance(token, str) and len(token) > 0
        self._token = token

    @property
    def token_type(self) -> str:
        return "Bearer"

    @property
    def token(self) -> str:
        return self._token


class AsyncTokenAuth(AsyncAuth):
    """Async fixed space-bound API key authentication."""

    def __init__(self, token: str):
        assert isinstance(token, str) and len(token) > 0
        self._token = token

    @property
    def token_type(self) -> str:
        return "Bearer"

    @property
    async def atoken(self) -> str:
        return self._token
