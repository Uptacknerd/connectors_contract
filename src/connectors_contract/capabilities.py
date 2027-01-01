"""Capability descriptors for broker connectors and data collectors.

Brokers expose different features; each connector advertises what it
supports via :attr:`connectors_contract.protocols.BrokerConnector.capabilities`.
Unsupported operations raise
:class:`connectors_contract.exceptions.ConnectorNotSupportedError` rather
than silently returning empty data.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class AssetClass(Enum):
    """Market-data asset classes a collector may support."""

    STOCK = "stock"
    CRYPTO = "crypto"
    FOREX = "forex"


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
        transaction_sync_modes: Transaction sync modes supported by the
            connector. Allowed values: ``"full"`` (full history sync) and
            ``"incremental"`` (sync since last sync date). Defaults to
            both.
        cash: Whether cash balances can be listed.
        portfolio_value_history: Whether a total-value time series can be
            fetched.
        fractional_positions: Whether position quantities may be fractional.
        currency_decimal_places: Number of decimal places used for currency
            amounts.
    """

    two_factor: bool = False
    two_factor_methods: tuple[TwoFactorMethod, ...] = ()
    session_persistence: bool = False
    multiple_accounts: bool = False
    positions: bool = False
    transactions: bool = False
    transaction_sync_modes: tuple[str, ...] = ("full", "incremental")
    cash: bool = False
    portfolio_value_history: bool = False
    fractional_positions: bool = True
    currency_decimal_places: int = 2


@dataclass(frozen=True)
class DataCollectorCapabilities:
    """Asset classes supported by a market-data collector."""

    supported_asset_classes: tuple[AssetClass, ...] = ()

    def supports(self, asset_class: AssetClass) -> bool:
        """Return whether this collector supports *asset_class*."""
        return asset_class in self.supported_asset_classes
