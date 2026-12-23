import logging

import pytest

from newcoze import setup_logging


def test_log():
    with pytest.raises(ValueError):
        setup_logging(123)

    setup_logging(logging.DEBUG)
