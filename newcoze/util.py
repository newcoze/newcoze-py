import sys
from enum import Enum
from typing import Any

from pydantic import BaseModel

if sys.version_info < (3, 10):

    async def anext(iterator, default=None):
        try:
            return await iterator.__anext__()
        except StopAsyncIteration:
            if default is not None:
                return default
            raise
else:
    from builtins import anext

    _ = anext


def remove_url_trailing_slash(base_url: str) -> str:
    if base_url:
        return base_url.rstrip("/")
    return base_url


def remove_none_values(d: dict) -> dict:
    return {k: (v.value if isinstance(v, Enum) else v) for k, v in d.items() if v is not None}


def dump_exclude_none(d: Any) -> Any:
    if d is None:
        return d
    elif isinstance(d, BaseModel):
        return dump_exclude_none(d.model_dump(exclude_none=True))
    elif isinstance(d, Enum):
        return d.value
    elif isinstance(d, dict):
        return {k: dump_exclude_none(v) for k, v in d.items() if v is not None}
    elif isinstance(d, list):
        return [dump_exclude_none(v) for v in d if v is not None]
    else:
        return d
