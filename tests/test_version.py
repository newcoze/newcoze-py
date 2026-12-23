from newcoze import VERSION
from newcoze.version import user_agent


def test_user_agent():
    res = user_agent()
    assert f"newcoze/{VERSION}" in res
    assert "python" in res
