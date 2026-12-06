"""Model round-trip and normalization tests for connectors_contract."""

from dataclasses import FrozenInstanceError

import pytest

from connectors_contract import (
    Account,
    CashBalance,
    LoginOutcome,
    LoginStatus,
    PortfolioValuePoint,
    Position,
    TradeSide,
    Transaction,
    TransactionKind,
    TwoFactorMethod,
)


def test_account_defaults_are_none():
    account = Account(id="508TI00000000000EUR", name="508TI00000000000EUR")
    assert account.account_type is None
    assert account.holder_label is None
    assert account.base_currency is None
    assert account.asset_count is None


def test_account_is_frozen():
    account = Account(id="123", name="x")
    with pytest.raises(FrozenInstanceError):
        account.id = "456"  # type: ignore[misc]


def test_position_minimal_and_full():
    minimal = Position(account_id="a1", name="AXA", currency="EUR", quantity=10.0)
    assert minimal.ticker is None
    assert minimal.unrealized_pl is None

    full = Position(
        account_id="a1",
        name="AXA",
        currency="EUR",
        quantity=10.0,
        instrument_id="p1",
        ticker="CS",
        isin="FR0000120628",
        market="XPAR",
        current_price=18.5,
        market_value=185.0,
        average_cost=17.0,
        unrealized_pl=15.0,
        unrealized_pl_percent=8.8,
        weight_percent=12.5,
    )
    assert full.market_value == 185.0
    assert full.weight_percent == 12.5


def test_transaction_side_and_kind():
    tx = Transaction(
        id="t1",
        account_id="a1",
        date="2026-01-15T10:30:00+01:00",
        side=TradeSide.BUY,
        kind=TransactionKind.TRADE,
        currency="EUR",
        quantity=5.0,
        price=100.0,
        gross_amount=500.0,
        fees=0.99,
        net_amount=500.99,
    )
    assert tx.side is TradeSide.BUY
    assert tx.kind is TransactionKind.TRADE
    assert tx.isin is None


def test_cash_balance_defaults():
    cash = CashBalance(currency="EUR", available=150.0)
    assert cash.unsettled is None
    assert cash.total is None


def test_portfolio_value_point():
    point = PortfolioValuePoint(date="2026-12-01", value=1803.4)
    assert point.value == 1803.4


def test_login_outcome_success():
    outcome = LoginOutcome(
        status=LoginStatus.SUCCESS,
        accounts=[Account(id="123456789", name="123456789")],
    )
    assert outcome.status is LoginStatus.SUCCESS
    assert len(outcome.accounts) == 1
    assert outcome.two_factor_methods == []
    assert outcome.remaining_attempts is None


def test_login_outcome_two_factor():
    outcome = LoginOutcome(
        status=LoginStatus.TWO_FACTOR_REQUIRED,
        two_factor_methods=[TwoFactorMethod.TOTP, TwoFactorMethod.SMS],
    )
    assert outcome.status is LoginStatus.TWO_FACTOR_REQUIRED
    assert TwoFactorMethod.TOTP in outcome.two_factor_methods
    assert outcome.accounts == []


def test_login_outcome_joint_account():
    outcome = LoginOutcome(
        status=LoginStatus.JOINT_ACCOUNT_PERSON_REQUIRED,
        persons=[{"id": "p1", "name": "John Doe"}],
    )
    assert outcome.persons[0]["id"] == "p1"


def test_two_factor_method_values():
    assert TwoFactorMethod.TOTP.value == "totp"
    assert TwoFactorMethod.IN_APP.value == "in_app"
    assert len(TwoFactorMethod) == 5


def test_transaction_kind_values():
    assert TransactionKind.TRADE.value == "trade"
    assert TransactionKind.CORPORATE_ACTION.value == "corporate_action"
