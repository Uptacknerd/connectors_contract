"""Common broker and market-data connector contracts."""

from connectors_contract.capabilities import (
    AssetClass,
    Capabilities,
    DataCollectorCapabilities,
    TwoFactorMethod,
)
from connectors_contract.exceptions import (
    AccountBlockedError,
    AuthenticationError,
    BadCredentialsError,
    CaptchaRequiredError,
    ConnectorDataError,
    ConnectorError,
    ConnectorHTTPError,
    ConnectorNotSupportedError,
    SessionExpiredError,
    TwoFactorRequiredError,
)
from connectors_contract.models import (
    Account,
    CashBalance,
    LoginOutcome,
    LoginStatus,
    PortfolioValuePoint,
    Position,
    TradeSide,
    Transaction,
    TransactionKind,
)
from connectors_contract.protocols import BrokerConnector, require_capability

__all__ = [
    "Account",
    "AccountBlockedError",
    "AssetClass",
    "AuthenticationError",
    "BadCredentialsError",
    "BrokerConnector",
    "Capabilities",
    "CaptchaRequiredError",
    "CashBalance",
    "ConnectorDataError",
    "ConnectorError",
    "ConnectorHTTPError",
    "ConnectorNotSupportedError",
    "DataCollectorCapabilities",
    "LoginOutcome",
    "LoginStatus",
    "PortfolioValuePoint",
    "Position",
    "SessionExpiredError",
    "TradeSide",
    "Transaction",
    "TransactionKind",
    "TwoFactorMethod",
    "TwoFactorRequiredError",
    "require_capability",
]
