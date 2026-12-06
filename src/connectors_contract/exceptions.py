"""Shared exception hierarchy for broker connectors.

Connectors map their native exceptions onto this hierarchy in their
adapter. The contract never imports a connector package.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:  # pragma: no cover
    from connectors_contract.capabilities import TwoFactorMethod


class ConnectorError(Exception):
    """Base class for all connector errors."""


class AuthenticationError(ConnectorError):
    """Authentication with the broker failed or is incomplete."""


class BadCredentialsError(AuthenticationError):
    """The username or password was rejected.

    Attributes:
        remaining_attempts: Attempts left before throttling, when the
            broker reports it (Degiro), else ``None``.
    """

    def __init__(
        self, message: str = "Bad credentials", *, remaining_attempts: int | None = None
    ) -> None:
        super().__init__(message)
        self.remaining_attempts = remaining_attempts


class TwoFactorRequiredError(AuthenticationError):
    """The broker requires a second factor to complete login.

    Attributes:
        methods: 2FA methods the broker offers for this account.
    """

    def __init__(
        self,
        message: str = "Two-factor authentication required",
        *,
        methods: list[TwoFactorMethod] | None = None,
    ) -> None:
        super().__init__(message)
        self.methods: list[TwoFactorMethod] = methods or []


class CaptchaRequiredError(AuthenticationError):
    """The broker requires a captcha before login can proceed."""


class AccountBlockedError(AuthenticationError):
    """The account is blocked or locked."""


class SessionExpiredError(AuthenticationError):
    """The current session is no longer valid."""


class ConnectorNotSupportedError(ConnectorError):
    """The operation is not available on this broker.

    Check :attr:`connectors_contract.capabilities.Capabilities` before
    calling optional operations.
    """


class ConnectorHTTPError(ConnectorError):
    """The broker returned an unexpected HTTP failure.

    Attributes:
        status_code: The HTTP status code, when known.
    """

    def __init__(self, message: str, *, status_code: int | None = None) -> None:
        super().__init__(message)
        self.status_code = status_code


class ConnectorDataError(ConnectorError):
    """The broker response could not be parsed or was invalid."""
