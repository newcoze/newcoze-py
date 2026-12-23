from typing import Any, AsyncIterator, List

import pytest

from newcoze.util import anext, dump_exclude_none, remove_none_values, remove_url_trailing_slash
from newcoze.workflows import WorkflowBasic, WorkflowMode
from newcoze.workflows.runs.run_histories import WorkflowRunMode


class ListAsyncIterator:
    def __init__(self, lst: List[Any]):
        self.lst = lst
        self.index = 0

    def __aiter__(self):
        return self

    async def __anext__(self):
        if self.index >= len(self.lst):
            raise StopAsyncIteration
        value = self.lst[self.index]
        self.index += 1
        return value


def to_async_iterator(lst: List[Any]) -> AsyncIterator:
    return ListAsyncIterator(lst)


def logid_key() -> str:
    """Header that carries the server side request log id."""
    return "x-tt-logid"


@pytest.mark.asyncio
async def test_anext():
    async_iterator = to_async_iterator(["mock"])
    assert "mock" == await anext(async_iterator)

    with pytest.raises(StopAsyncIteration):
        await anext(async_iterator)


def test_remove_url_trailing_slash():
    base = "https://api.newcoze.test"
    assert remove_url_trailing_slash(None) is None
    assert remove_url_trailing_slash(base) == base
    assert remove_url_trailing_slash(base + "/") == base
    assert remove_url_trailing_slash(base + "//") == base
    assert remove_url_trailing_slash(base + "///") == base


def _basic() -> WorkflowBasic:
    return WorkflowBasic(workflow_id="1", workflow_name="test")


def _basic_dict() -> dict:
    return {
        "workflow_id": "1",
        "workflow_name": "test",
        "workflow_mode": "workflow",
        "description": "",
        "latest_version": "",
    }


def test_remove_none_values():
    assert remove_none_values({"a": 1, "b": None}) == {"a": 1}
    assert remove_none_values({}) == {}


def test_dump_exclude_none():
    # simple
    assert int(1) == dump_exclude_none(1)
    assert "test" == dump_exclude_none("test")
    assert "workflow" == dump_exclude_none(WorkflowMode.WORKFLOW)
    assert int(1) == dump_exclude_none(WorkflowRunMode.STREAMING)
    assert _basic_dict() == dump_exclude_none(_basic())
    # dict
    assert {"a": 1} == dump_exclude_none({"a": 1})
    assert {"a": 1} == dump_exclude_none({"a": 1, "b": None})
    # dict of dict
    assert {"a": {"b": 1}} == dump_exclude_none({"a": {"b": 1}})
    assert {"a": _basic_dict()} == dump_exclude_none({"a": _basic()})
    assert [{"a": _basic_dict()}] == dump_exclude_none([{"a": _basic()}])
    # list
    assert [1] == dump_exclude_none([1])
    assert dump_exclude_none(None) is None
