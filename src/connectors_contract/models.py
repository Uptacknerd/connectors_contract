"""Normalized data models shared by all broker connectors.

All models are frozen dataclasses. Fields a broker cannot provide are
``None`` (or an empty list), never fabricated.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum

from connectors_contract.capabilities import TwoFactorMethod


class TransactionKind(Enum):
    """Normalized transaction category across brokers."""

    TRADE = "trade"
    DIVIDEND = "dividend"
    TRANSFER = "transfer"
    FEE = "fee"
    TAX = "tax"
    CORPORATE_ACTION = "corporate_action"
    OTHER = "other"


class TradeSide(Enum):
    """Normalized buy/sell side of a transaction."""

    BUY = "BUY"
    SELL = "SELL"
    OTHER = "OTHER"


class LoginStatus(Enum):
    """Outcome status of a login attempt."""

    SUCCESS = "success"
    TWO_FACTOR_REQUIRED = "two_factor_required"
    CAPTCHA_REQUIRED = "captcha_required"
    JOINT_ACCOUNT_PERSON_REQUIRED = "joint_account_person_required"


@dataclass(frozen=True)
class Account:
    """One portfolio/account of a logged-in user.

    Attributes:
        id: Broker account identifier (BD: ``508TI...EUR``; Degiro:
            ``intAccount``).
        name: Display name.
        account_type: Broker account type (BD: ``PEA``/``CTO``), or
            ``None`` when the broker does not expose one.
        holder_label: Account holder label, when known.
        base_currency: ISO 4217 base currency, when known.
        asset_count: Number of held instruments, when known.
    """

    id: str
    name: str
    account_type: str | None = None
    holder_label: str | None = None
    base_currency: str | None = None
    asset_count: int | None = None


@dataclass(frozen=True)
class Position:
    """A current holding in an account.

    Attributes:
        account_id: Owning :attr:`Account.id`.
        instrument_id: Broker product id, when the broker exposes one.
        name: Instrument display name.
        ticker: Ticker symbol, when known.
        isin: ISIN, when resolvable.
        market: Exchange/market code, when known.
        currency: Position currency (ISO 4217).
        quantity: Units held.
        current_price: Latest price per unit, when known.
        market_value: ``quantity * price`` in position currency, when
            known.
        average_cost: Average cost per unit (BD: ``pru``; Degiro:
            ``break_even_price``), when known.
        unrealized_pl: Signed unrealized P/L in base currency, when
            available.
        unrealized_pl_percent: Unrealized P/L as percent of cost basis,
            when available.
        weight_percent: Weight in the portfolio (0-100), when known.
    """

    account_id: str
    name: str
    currency: str
    quantity: float
    instrument_id: str | None = None
    ticker: str | None = None
    isin: str | None = None
    market: str | None = None
    current_price: float | None = None
    market_value: float | None = None
    average_cost: float | None = None
    unrealized_pl: float | None = None
    unrealized_pl_percent: float | None = None
    weight_percent: float | None = None


@dataclass(frozen=True)
class Transaction:
    """A trade or corporate action in an account.

    Attributes:
        id: Broker transaction id.
        account_id: Owning :attr:`Account.id`.
        date: ISO 8601 date(-time).
        side: Normalized buy/sell side.
        kind: Normalized transaction category.
        instrument_id: Broker product id, when exposed.
        name: Instrument display name, when known.
        ticker: Ticker symbol, when known.
        isin: ISIN, when resolvable.
        quantity: Units (signed for sells on some brokers), when known.
        price: Price per unit, when known.
        gross_amount: Trade total in trading currency, when known.
        fees: Total fees in base currency, when known.
        net_amount: Total +/- fees in base currency, when known.
        currency: Trading currency (ISO 4217).
    """

    id: str
    account_id: str
    date: str
    side: TradeSide
    kind: TransactionKind
    currency: str
    instrument_id: str | None = None
    name: str | None = None
    ticker: str | None = None
    isin: str | None = None
    quantity: float | None = None
    price: float | None = None
    gross_amount: float | None = None
    fees: float | None = None
    net_amount: float | None = None


@dataclass(frozen=True)
class CashBalance:
    """Cash held in one currency.

    Attributes:
        currency: ISO 4217 currency code.
        available: Free/available cash.
        unsettled: Cash from trades not yet settled, when known.
        total: Total cash in this currency, when known.
    """

    currency: str
    available: float
    unsettled: float | None = None
    total: float | None = None


@dataclass(frozen=True)
class PortfolioValuePoint:
    """One point of the total-account-value time series.

    Attributes:
        date: ISO date (``YYYY-MM-DD``).
        value: Total account value in base currency.
    """

    date: str
    value: float


@dataclass(frozen=True)
class LoginOutcome:
    """Result of a :meth:`connectors_contract.protocols.BrokerConnector.login`
    call.

    Attributes:
        status: Outcome status.
        accounts: Accounts available after a successful login.
        two_factor_methods: 2FA methods offered when
            ``status`` is :attr:`LoginStatus.TWO_FACTOR_REQUIRED`.
        remaining_attempts: Attempts left before throttling, when the
            broker reports it.
        persons: Joint-account persons (Degiro), when applicable.
    """

    status: LoginStatus
    accounts: list[Account] = field(default_factory=list)
    two_factor_methods: list[TwoFactorMethod] = field(default_factory=list)
    remaining_attempts: int | None = None
    persons: list[dict] = field(default_factory=list)
