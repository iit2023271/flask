import warnings
from io import StringIO

import pytest

import flask


def test_suppressed_exception_logging():
    class SuppressedFlask(flask.Flask):
        def log_exception(self, ctx, exc_info):
            pass

    out = StringIO()
    app = SuppressedFlask(__name__)

    @app.route("/")
    def index():
        raise Exception("test")

    rv = app.test_client().get("/", errors_stream=out)
    assert rv.status_code == 500
    assert b"Internal Server Error" in rv.data
    assert not out.getvalue()


def test_legacy_subclass_wrappers_are_not_repeated():
    original = flask.Flask.dispatch_request

    try:
        with pytest.warns(DeprecationWarning, match="dispatch_request") as record:

            class Legacy(flask.Flask):
                def dispatch_request(self):
                    return "legacy"

        assert len(record) == 1
        wrapped_base = flask.Flask.dispatch_request

        # Subclassing without overriding again must not warn or re-wrap.
        with warnings.catch_warnings(record=True) as record:
            warnings.simplefilter("always")

            class Inherited(Legacy):
                pass

        assert record == []
        assert Inherited.dispatch_request is Legacy.dispatch_request
        assert flask.Flask.dispatch_request is wrapped_base

        # A fresh legacy override still warns, but the base method
        # must not be wrapped again.
        with pytest.warns(DeprecationWarning, match="dispatch_request") as record:

            class AnotherLegacy(flask.Flask):
                def dispatch_request(self):
                    return "another"

        assert len(record) == 1
        assert flask.Flask.dispatch_request is wrapped_base
    finally:
        flask.Flask.dispatch_request = original
