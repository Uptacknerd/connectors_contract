"""Exception hierarchy tests for connectors_contract."""

from connectors_contract import (
    AccountBlockedError,
    AuthenticationError,
    BadCredentialsError,
    CaptchaRequiredError,
    ConnectorDataError,
    ConnectorError,
    ConnectorHTTPError,
    ConnectorNotSupportedError,
    SessionExpiredError,
    TwoFactorMethod,
    TwoFactorRequiredError,
)


def test_hierarchy():
    assert issubclass(AuthenticationError, ConnectorError)
    for exc in (
        BadCredentialsError,
        TwoFactorRequiredError,
        CaptchaRequiredError,
        AccountBlockedError,
        SessionExpiredError,
    ):
        assert issubclass(exc, AuthenticationError)
    for exc in (ConnectorNotSupportedError, ConnectorHTTPError, ConnectorDataError):
        assert issubclass(exc, ConnectorError)
        assert not issubclass(exc, AuthenticationError)


def test_bad_credentials_remaining_attempts():
    exc = BadCredentialsError("nope", remaining_attempts=3)
    assert exc.remaining_attempts == 3
    assert str(exc) == "nope"

    exc2 = BadCredentialsError()
    assert exc2.remaining_attempts is None


def test_two_factor_required_methods():
    methods = [TwoFactorMethod.TOTP]
    exc = TwoFactorRequiredError(methods=methods)
    assert exc.methods == methods

    exc2 = TwoFactorRequiredError()
    assert exc2.methods == []


def test_http_error_status_code():
    exc = ConnectorHTTPError("boom", status_code=403)
    assert exc.status_code == 403
    exc2 = ConnectorHTTPError("boom")
    assert exc2.status_code is None


def test_not_supported_error_message():
    exc = ConnectorNotSupportedError("list_transactions is not supported")
    assert "not supported" in str(exc)
