"""Capability descriptor for broker connectors.

Brokers expose different features; each connector advertises what it
supports via :attr:`connectors_contract.protocols.BrokerConnector.capabilities`.
Unsupported operations raise
:class:`connectors_contract.exceptions.ConnectorNotSupportedError` rather
than silently returning empty data.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class TwoFactorMethod(Enum):
    """A second-factor authentication method offered by a broker."""

    TOTP = "totp"
    SMS = "sms"
    EMAIL = "email"
    IN_APP = "in_app"
    DEVICE_PASSCODE = "device_passcode"


@dataclass(frozen=True)
class Capabilities:
    """What a connector supports.

    Attributes:
        two_factor: Whether the broker supports 2FA login.
        two_factor_methods: The 2FA methods available (empty when
            ``two_factor`` is False).
        session_persistence: Whether the connector stores and restores
            sessions itself (e.g. Bourse Direct via keyring).
        multiple_accounts: Whether the broker allows several accounts per
            login (Degiro: False; Bourse Direct: True).
        positions: Whether current holdings can be listed.
        transactions: Whether transaction history can be listed.
        cash: Whether cash balances can be listed.
        portfolio_value_history: Whether a total-value time series can be
            fetched.
    """

    two_factor: bool = False
    two_factor_methods: tuple[TwoFactorMethod, ...] = ()
    session_persistence: bool = False
    multiple_accounts: bool = False
    positions: bool = False
    transactions: bool = False
    cash: bool = False
    portfolio_value_history: bool = False
