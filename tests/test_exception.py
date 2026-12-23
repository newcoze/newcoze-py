from newcoze import NewcozeAPIError, NewcozeInvalidEventError


def test_newcoze_error():
    err = NewcozeAPIError(1, "msg", "logid")
    assert err.code == 1
    assert err.msg == "msg"
    assert err.logid == "logid"
    assert str(err) == "code: 1, msg: msg, logid: logid"

    err = NewcozeAPIError(None, "msg", "logid")
    assert err.code is None
    assert err.msg == "msg"
    assert err.logid == "logid"
    assert str(err) == "msg: msg, logid: logid"

    err = NewcozeInvalidEventError("event", "xxx", "logid")
    assert str(err) == "invalid event, field: event, data: xxx, logid: logid"

    err = NewcozeInvalidEventError("", "xxx", "logid")
    assert str(err) == "invalid event, data: xxx, logid: logid"
