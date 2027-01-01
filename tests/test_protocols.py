"""Protocol conformance tests with a fake connector implementation."""

from datetime import date
from typing_extensions import Self

import pytest
from connectors_contract import (
    Account,
    AssetClass,
    BrokerConnector,
    Capabilities,
    CashBalance,
    ConnectorNotSupportedError,
    DataCollectorCapabilities,
    LoginOutcome,
    LoginStatus,
    PortfolioValuePoint,
    Position,
    TradeSide,
    Transaction,
    TransactionKind,
    TwoFactorMethod,
    require_capability,
)


class FakeConnector:
    """Minimal in-memory connector conforming to BrokerConnector."""

    broker = "fake"

    def __init__(self, capabilities: Capabilities | None = None) -> None:
        self.capabilities = capabilities or Capabilities(
            two_factor=True,
            two_factor_methods=(TwoFactorMethod.TOTP,),
            session_persistence=True,
            multiple_accounts=True,
            positions=True,
            transactions=True,
            cash=True,
            portfolio_value_history=True,
        )
        self._authenticated = False
        self._closed = False
        self.accounts = [Account(id="a1", name="Account 1", base_currency="EUR")]
        self.positions = [
            Position(account_id="a1", name="AXA", currency="EUR", quantity=10.0)
        ]
        self.transactions = [
            Transaction(
                id="t1",
                account_id="a1",
                date="2026-01-15",
                side=TradeSide.BUY,
                kind=TransactionKind.TRADE,
                currency="EUR",
            )
        ]
        self.cash = [CashBalance(currency="EUR", available=100.0)]
        self.value_series = [PortfolioValuePoint(date="2026-12-01", value=1000.0)]

    async def __aenter__(self) -> Self:
        return self

    async def __aexit__(self, *exc: object) -> None:
        await self.close()

    async def close(self) -> None:
        self._closed = True

    @property
    def authenticated(self) -> bool:
        return self._authenticated

    async def login(self, username: str, password: str) -> LoginOutcome:
        if password != "secret":
            return LoginOutcome(status=LoginStatus.TWO_FACTOR_REQUIRED)
        self._authenticated = True
        return LoginOutcome(status=LoginStatus.SUCCESS, accounts=list(self.accounts))

    async def login_with_2fa(
        self,
        username: str,
        password: str,
        code: str,
        method: TwoFactorMethod,
        *,
        trusted_device: bool = False,
    ) -> LoginOutcome:
        self._authenticated = True
        return LoginOutcome(status=LoginStatus.SUCCESS, accounts=list(self.accounts))

    async def logout(self) -> None:
        self._authenticated = False

    async def restore_session(self, username: str) -> bool:
        return False

    async def verify_session(self) -> bool:
        return self._authenticated

    async def list_accounts(self) -> list[Account]:
        return list(self.accounts)

    async def list_positions(self, account_id: str) -> list[Position]:
        return [p for p in self.positions if p.account_id == account_id]

    async def get_portfolio_value(
        self, account_id: str, period: str = "ONE_YEAR"
    ) -> list[PortfolioValuePoint]:
        return list(self.value_series)

    async def list_transactions(
        self,
        account_id: str,
        *,
        from_date: date | None = None,
        to_date: date | None = None,
        kinds: list[TransactionKind] | None = None,
    ) -> list[Transaction]:
        txs = [t for t in self.transactions if t.account_id == account_id]
        if kinds is not None:
            txs = [t for t in txs if t.kind in kinds]
        return txs

    async def get_cash(self, account_id: str) -> list[CashBalance]:
        return list(self.cash)


class LimitedConnector(FakeConnector):
    """Connector without transactions or cash support."""

    def __init__(self) -> None:
        super().__init__(
            capabilities=Capabilities(positions=True, multiple_accounts=False)
        )

    async def list_transactions(self, account_id, **kwargs):
        require_capability(self.capabilities.transactions, "list_transactions")
        return []

    async def get_cash(self, account_id):
        require_capability(self.capabilities.cash, "get_cash")
        return []

    async def restore_session(self, username):
        require_capability(self.capabilities.session_persistence, "restore_session")
        return False


def test_fake_connector_satisfies_protocol():
    connector = FakeConnector()
    assert isinstance(connector, BrokerConnector)


def test_protocol_attributes():
    connector = FakeConnector()
    assert connector.broker == "fake"
    assert isinstance(connector.capabilities, Capabilities)


async def test_login_success_and_logout():
    async with FakeConnector() as connector:
        outcome = await connector.login("user", "secret")
        assert outcome.status is LoginStatus.SUCCESS
        assert connector.authenticated
        assert len(outcome.accounts) == 1
        await connector.logout()
        assert not connector.authenticated
    assert connector._closed


async def test_login_two_factor_then_complete():
    async with FakeConnector() as connector:
        outcome = await connector.login("user", "wrong")
        assert outcome.status is LoginStatus.TWO_FACTOR_REQUIRED
        assert not connector.authenticated
        outcome = await connector.login_with_2fa(
            "user", "wrong", "123456", TwoFactorMethod.TOTP
        )
        assert outcome.status is LoginStatus.SUCCESS
        assert connector.authenticated


async def test_list_operations():
    async with FakeConnector() as connector:
        await connector.login("user", "secret")
        accounts = await connector.list_accounts()
        assert [a.id for a in accounts] == ["a1"]
        positions = await connector.list_positions("a1")
        assert positions[0].name == "AXA"
        assert await connector.list_positions("unknown") == []
        value = await connector.get_portfolio_value("a1", period="ONE_MONTH")
        assert value[0].value == 1000.0
        txs = await connector.list_transactions("a1")
        assert len(txs) == 1
        txs_dividends = await connector.list_transactions(
            "a1", kinds=[TransactionKind.DIVIDEND]
        )
        assert txs_dividends == []
        cash = await connector.get_cash("a1")
        assert cash[0].currency == "EUR"


async def test_session_persistence_methods():
    async with FakeConnector() as connector:
        assert await connector.restore_session("user") is False
        assert await connector.verify_session() is False


async def test_unsupported_operations_raise():
    connector = LimitedConnector()
    with pytest.raises(ConnectorNotSupportedError):
        await connector.list_transactions("a1")
    with pytest.raises(ConnectorNotSupportedError):
        await connector.get_cash("a1")
    with pytest.raises(ConnectorNotSupportedError):
        await connector.restore_session("user")


def test_require_capability_helper():
    require_capability(True, "op")  # no raise
    with pytest.raises(ConnectorNotSupportedError, match="op"):
        require_capability(False, "op")


def test_capabilities_defaults():
    caps = Capabilities()
    assert caps.two_factor is False
    assert caps.two_factor_methods == ()
    assert caps.session_persistence is False
    assert caps.multiple_accounts is False
    assert caps.positions is False
    assert caps.transactions is False
    assert caps.cash is False
    assert caps.portfolio_value_history is False
    assert caps.transaction_sync_modes == ("full", "incremental")


def test_capabilities_can_declare_full_only_transaction_sync():
    caps = Capabilities(transactions=True, transaction_sync_modes=("full",))
    assert caps.transaction_sync_modes == ("full",)


def test_data_collector_capabilities_for_market_asset_classes():
    capabilities = DataCollectorCapabilities(
        supported_asset_classes=(
            AssetClass.STOCK,
            AssetClass.CRYPTO,
            AssetClass.FOREX,
        )
    )

    assert capabilities.supports(AssetClass.STOCK)
    assert capabilities.supports(AssetClass.CRYPTO)
    assert capabilities.supports(AssetClass.FOREX)


def test_data_collector_capabilities_default_to_no_supported_assets():
    capabilities = DataCollectorCapabilities()

    assert capabilities.supported_asset_classes == ()
    assert not capabilities.supports(AssetClass.STOCK)
