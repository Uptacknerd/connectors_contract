"""The :class:`BrokerConnector` protocol: the common broker interface.

Connectors conform structurally (via adapters); the contract never
imports a connector package. Unsupported operations raise
:class:`connectors_contract.exceptions.ConnectorNotSupportedError`.
"""

from __future__ import annotations

import sys
from datetime import date

if sys.version_info >= (3, 11):
    from typing import Self
else:  # pragma: no cover
    from typing_extensions import Self

from typing import Protocol, runtime_checkable

from connectors_contract.capabilities import Capabilities, TwoFactorMethod
from connectors_contract.exceptions import ConnectorNotSupportedError
from connectors_contract.models import (
    Account,
    CashBalance,
    LoginOutcome,
    PortfolioValuePoint,
    Position,
    Transaction,
    TransactionKind,
)


@runtime_checkable
class BrokerConnector(Protocol):
    """Broker-agnostic connector interface.

    Implementations map their broker-specific client onto this surface.
    All methods are coroutines; use the connector as an async context
    manager or call :meth:`close` when finished.
    """

    broker: str
    """Broker identifier, e.g. ``"boursedirect"`` or ``"degiro"``."""

    capabilities: Capabilities
    """What this connector supports; check before optional operations."""

    # --- lifecycle -----------------------------------------------------

    async def __aenter__(self) -> Self: ...

    async def __aexit__(self, *exc: object) -> None: ...

    async def close(self) -> None:
        """Release underlying HTTP resources."""
        ...

    # --- authentication --------------------------------------------------

    @property
    def authenticated(self) -> bool:
        """Whether a valid session is currently established."""
        ...

    async def login(self, username: str, password: str) -> LoginOutcome:
        """Log in with username and password.

        Returns a :class:`LoginOutcome`; when
        :attr:`~connectors_contract.models.LoginStatus.status` is
        :attr:`~connectors_contract.models.LoginStatus.TWO_FACTOR_REQUIRED`,
        continue with :meth:`login_with_2fa`.
        """
        ...

    async def login_with_2fa(
        self,
        username: str,
        password: str,
        code: str,
        method: TwoFactorMethod,
        *,
        trusted_device: bool = False,
    ) -> LoginOutcome:
        """Validate a 2FA code and complete a pending login."""
        ...

    async def logout(self) -> None:
        """End the current session."""
        ...

    # --- session persistence (optional; see capabilities) ---------------

    async def restore_session(self, username: str) -> bool:
        """Restore a previously saved session; ``False`` when none exists.

        Raises :class:`~connectors_contract.exceptions.ConnectorNotSupportedError`
        when ``capabilities.session_persistence`` is False.
        """
        ...

    async def verify_session(self) -> bool:
        """Check that the current (possibly restored) session is valid.

        Raises :class:`~connectors_contract.exceptions.ConnectorNotSupportedError`
        when the broker has no session-verification endpoint.
        """
        ...

    # --- portfolio -------------------------------------------------------

    async def list_accounts(self) -> list[Account]:
        """List the accounts available to the logged-in user.

        Always returns a list, even for single-account brokers.
        """
        ...

    async def list_positions(self, account_id: str) -> list[Position]:
        """List current holdings of one account.

        Raises :class:`~connectors_contract.exceptions.ConnectorNotSupportedError`
        when ``capabilities.positions`` is False.
        """
        ...

    async def get_portfolio_value(
        self, account_id: str, period: str = "ONE_YEAR"
    ) -> list[PortfolioValuePoint]:
        """Fetch the total-account-value time series.

        Raises :class:`~connectors_contract.exceptions.ConnectorNotSupportedError`
        when ``capabilities.portfolio_value_history`` is False.
        """
        ...

    # --- transactions & cash ---------------------------------------------

    async def list_transactions(
        self,
        account_id: str,
        *,
        from_date: date | None = None,
        to_date: date | None = None,
        kinds: list[TransactionKind] | None = None,
    ) -> list[Transaction]:
        """List transactions for one account, newest first.

        Raises :class:`~connectors_contract.exceptions.ConnectorNotSupportedError`
        when ``capabilities.transactions`` is False.
        """
        ...

    async def get_cash(self, account_id: str) -> list[CashBalance]:
        """List cash balances per currency for one account.

        Raises :class:`~connectors_contract.exceptions.ConnectorNotSupportedError`
        when ``capabilities.cash`` is False.
        """
        ...


def require_capability(supported: bool, operation: str) -> None:
    """Raise :class:`ConnectorNotSupportedError` when *supported* is False.

    Helper for connector adapters implementing optional operations.
    """
    if not supported:
        raise ConnectorNotSupportedError(
            f"{operation} is not supported by this connector"
        )
