# connectors-contract

Common Python interface (protocol + shared data models) for broker API
connectors. The first two implementations are:

- `boursedirect_api` — async client for Bourse Direct (`BourseDirectClient`)
- `degiro_api` — async client for Degiro (`DegiroClient`)

The goal is to let a portfolio manager application code against one
broker-agnostic interface, while each connector keeps its own HTTP,
authentication, and parsing details.

The package also defines `DataCollectorCapabilities` for market-data
collectors. Collectors declare support for stocks, crypto, and/or forex
using `AssetClass`.

## Design principles

1. **Async-first.** Both existing clients are `httpx.AsyncClient`-based;
   every interface method is a coroutine.
2. **Structural typing.** The interface is defined with `typing.Protocol`
   (runtime-checkable where useful), so existing clients can conform
   without inheriting from it. Adapters may be added later where a client
   cannot conform directly.
3. **Normalized models live here.** Each connector keeps its own rich
   models (e.g. Degiro's `Position` with dozens of fields), but the
   contract defines a minimal, normalized model per concept that every
   connector can map to.
4. **Capabilities, not promises.** Brokers expose different features
   (Bourse Direct pushes its full order history over a WebSocket and
   filters transactions client-side; Degiro has one portfolio per
   account). The interface declares the full surface;
   each connector advertises what it supports via a `capabilities`
   descriptor, and unsupported operations raise `ConnectorNotSupportedError`
   rather than silently returning empty data.
5. **No credentials in the contract.** The contract never stores or
   transmits passwords, session ids, or device tokens in its models.
   Session persistence is a connector concern (Bourse Direct uses
   `keyring`; Degiro leaves persistence to the application).
6. **Politeness is a connector concern.** Delays, browser-like headers,
   and sequential requests stay inside each connector.

## Package layout

```
connectors-contract/
├── pyproject.toml
├── README.md
└── src/
    └── connectors_contract/
        ├── __init__.py          # public exports
        ├── models.py            # normalized dataclasses
        ├── exceptions.py        # shared exception hierarchy
        ├── capabilities.py      # capability descriptor
        └── protocols.py         # BrokerConnector protocol(s)
```

Dependencies: none beyond the standard library (`datetime`, `enum`,
`dataclasses`, `typing`). Connectors depend on this package, never the
reverse.

## Normalized data models

All models are frozen dataclasses. Fields that a broker cannot provide are
`None` (or an empty list), never fabricated.

### `Account` — one portfolio/account of a logged-in user

| Field | Type | Notes |
| --- | --- | --- |
| `id` | `str` | Broker account identifier (BD: `508TI…EUR`; Degiro: `intAccount`). |
| `name` | `str` | Display name (BD: account number; Degiro: derived label). |
| `account_type` | `str \| None` | BD: `PEA`/`CTO`; Degiro: `None` (single account type). |
| `holder_label` | `str \| None` | BD: card label; Degiro: `None`. |
| `base_currency` | `str \| None` | ISO 4217 (Degiro from `account/info`; BD unverified). |
| `asset_count` | `int \| None` | Number of held instruments, when known. |

`list_accounts()` always returns a **list**, even for Degiro (one entry),
so multi-account brokers fit the same shape.

### `Position` — a current holding

| Field | Type | Notes |
| --- | --- | --- |
| `account_id` | `str` | Owning `Account.id`. |
| `instrument_id` | `str` | Broker product id (BD: none → ticker-based; Degiro: product id). |
| `name` | `str` | Instrument display name. |
| `ticker` | `str \| None` | Ticker symbol. |
| `isin` | `str \| None` | ISIN when resolvable. |
| `market` | `str \| None` | Exchange/market code (BD: `XPAR`…; Degiro: `None`). |
| `currency` | `str` | Position currency. |
| `quantity` | `float` | Units held. |
| `current_price` | `float \| None` | Latest price per unit. |
| `market_value` | `float \| None` | `quantity × price` in position currency. |
| `average_cost` | `float \| None` | BD: `pru`; Degiro: `break_even_price`. |
| `unrealized_pl` | `float \| None` | Signed P/L in base currency when available. |
| `unrealized_pl_percent` | `float \| None` | P/L as percent of cost basis. |
| `weight_percent` | `float \| None` | Weight in the portfolio (0–100), when known. |

### `Transaction` — a trade or corporate action

| Field | Type | Notes |
| --- | --- | --- |
| `id` | `str` | Broker transaction id. |
| `account_id` | `str` | Owning `Account.id`. |
| `date` | `str` | ISO 8601 date(-time). |
| `side` | `"BUY" \| "SELL" \| "OTHER"` | Normalized from BD buy/sell and Degiro `B`/`S`. |
| `kind` | `TransactionKind` | Enum: `TRADE`, `DIVIDEND`, `TRANSFER`, `FEE`, `TAX`, `CORPORATE_ACTION`, `OTHER`. |
| `instrument_id` / `name` / `ticker` / `isin` | as above | Product identity. |
| `quantity` | `float \| None` | Units (signed for Degiro sells). |
| `price` | `float \| None` | Price per unit. |
| `gross_amount` | `float \| None` | Trade total in trading currency. |
| `fees` | `float \| None` | Total fees in base currency. |
| `net_amount` | `float \| None` | Total ± fees in base currency. |
| `currency` | `str` | Trading currency. |

### `CashBalance` — cash per currency

| Field | Type | Notes |
| --- | --- | --- |
| `currency` | `str` | ISO 4217. |
| `available` | `float` | Free/available cash. |
| `unsettled` | `float \| None` | Unsettled trade cash (Degiro). |
| `total` | `float \| None` | Total cash in this currency. |

### `PortfolioValuePoint` — total value time series

| Field | Type | Notes |
| --- | --- | --- |
| `date` | `str` | ISO date `YYYY-MM-DD`. |
| `value` | `float` | Total account value in base currency. |

### `LoginOutcome` — result of `login()`

| Field | Type | Notes |
| --- | --- | --- |
| `status` | `LoginStatus` | Enum: `SUCCESS`, `TWO_FACTOR_REQUIRED`, `CAPTCHA_REQUIRED`, `JOINT_ACCOUNT_PERSON_REQUIRED`. |
| `accounts` | `list[Account]` | Populated on `SUCCESS`. |
| `two_factor_methods` | `list[TwoFactorMethod]` | Populated on `TWO_FACTOR_REQUIRED` (BD: active systems; Degiro: statusText-derived). |
| `remaining_attempts` | `int \| None` | Degiro `remainingAttempts`. |
| `persons` | `list[dict]` | Degiro joint-account persons, when applicable. |

`TwoFactorMethod` is an enum: `TOTP`, `SMS`, `EMAIL`, `IN_APP`,
`DEVICE_PASSCODE`.

## Exception hierarchy

```
ConnectorError(Exception)
├── AuthenticationError
│   ├── BadCredentialsError        (remaining_attempts: int | None)
│   ├── TwoFactorRequiredError     (methods: list[TwoFactorMethod])
│   ├── CaptchaRequiredError
│   ├── AccountBlockedError
│   └── SessionExpiredError
├── ConnectorNotSupportedError     (operation not available on this broker)
├── ConnectorHTTPError             (status_code: int | None)
└── ConnectorDataError             (unparseable/invalid response)
```

These classes are stable inheritance bases. Connectors may either map
their native exceptions onto this hierarchy in an adapter, or inherit
from these classes directly — e.g. `class DegiroError(ConnectorError)`
or `class BadCredentialsError(LoginError, contract.BadCredentialsError)`
via multiple inheritance with their own broker-specific bases. The
contract never imports a connector.

## Capability descriptor

```python
@dataclass(frozen=True)
class Capabilities:
    two_factor: bool = False
    two_factor_methods: tuple[TwoFactorMethod, ...] = ()
    session_persistence: bool = False  # connector stores/restores sessions itself
    multiple_accounts: bool = False  # Degiro: False; Bourse Direct: True
    positions: bool = False
    transactions: bool = False
    cash: bool = False
    portfolio_value_history: bool = False
    transaction_sync_modes: tuple[str, ...] = ("full", "incremental")
    # "full" = full history sync, "incremental" = sync since last known date
```

Each connector exposes `capabilities: Capabilities`. Callers check
capabilities before invoking optional operations; the protocol methods
still raise `ConnectorNotSupportedError` when called regardless.

### Market-data collectors

Collectors can use a separate descriptor to declare supported asset
classes without mixing market-data support into broker capabilities:

```python
from connectors_contract import AssetClass, DataCollectorCapabilities

capabilities = DataCollectorCapabilities(
    supported_asset_classes=(AssetClass.STOCK, AssetClass.FOREX)
)
if capabilities.supports(AssetClass.STOCK):
    ...
```

`AssetClass` currently defines `STOCK`, `CRYPTO`, and `FOREX`. The
supported-assets tuple defaults to empty so a collector must explicitly
declare its coverage.

## The `BrokerConnector` protocol

```python
class BrokerConnector(Protocol):
    broker: str  # "boursedirect" | "degiro" | ...
    capabilities: Capabilities

    # --- lifecycle -----------------------------------------------------
    async def __aenter__(self) -> "BrokerConnector": ...
    async def __aexit__(self, *exc: object) -> None: ...
    async def close(self) -> None: ...

    # --- authentication ------------------------------------------------
    @property
    def authenticated(self) -> bool: ...

    async def login(self, username: str, password: str) -> LoginOutcome: ...
    async def login_with_2fa(
        self,
        username: str,
        password: str,
        code: str,
        method: TwoFactorMethod,
        *,
        trusted_device: bool = False,
    ) -> LoginOutcome: ...
    async def logout(self) -> None: ...

    # --- session persistence (optional; see capabilities) --------------
    async def restore_session(self, username: str) -> bool: ...
    async def verify_session(self) -> bool: ...

    # --- portfolio ------------------------------------------------------
    async def list_accounts(self) -> list[Account]: ...
    async def list_positions(self, account_id: str) -> list[Position]: ...
    async def get_portfolio_value(
        self, account_id: str, period: str = "ONE_YEAR"
    ) -> list[PortfolioValuePoint]: ...

    # --- transactions & cash -------------------------------------------
    async def list_transactions(
        self,
        account_id: str,
        *,
        from_date: date | None = None,
        to_date: date | None = None,
        kinds: list[TransactionKind] | None = None,
    ) -> list[Transaction]: ...
    async def get_cash(self, account_id: str) -> list[CashBalance]: ...
```

### Conformance notes per connector

**`degiro_api.DegiroClient`** — closest fit; needs a thin adapter:

- `login()` returns `LoginResult`; map to `LoginOutcome`
  (`statusText` → `LoginStatus` + `TwoFactorMethod`).
- `get_portfolios()` → `list_accounts()` (single `intAccount` entry).
- `get_positions()` → `list_positions()` (map `Position` fields;
  `break_even_price` → `average_cost`, `unrealized_pl_base` →
  `unrealized_pl`).
- `get_transactions()` → `list_transactions()` (map `TransactionType`
  ids → `TransactionKind`).
- `get_cash()` → `get_cash()` (map `CashOverview.balances`).
- `get_portfolio_value()` → same name (period strings already match).
- Session persistence: Degiro leaves it to the application, so
  `capabilities.session_persistence = False` and `restore_session` /
  `verify_session` raise `ConnectorNotSupportedError` (or the adapter
  wraps an application-provided store later).

**`boursedirect_api.BourseDirectClient`** — needs more adaptation:

- `login()` returns a raw dict with `two_factor_required`; map to
  `LoginOutcome`. `login_with_2fa()` maps directly
  (`method="totp"|"sms"` → `TwoFactorMethod`).
- `list_portfolios()` → `list_accounts()` (already a list of
  `Portfolio`; map `account_type`, `label`, `asset_count`).
- `list_positions(portfolio_id)` → `list_positions(account_id)` (BD
  `Position` maps well: `pru` → `average_cost`, `gain_loss_percent` →
  `unrealized_pl_percent`, `weight` → `weight_percent`).
- Transactions and cash: **not yet verified** for Bourse Direct —
  `capabilities.transactions = False`, `capabilities.cash = False` until
  endpoint contracts are discovered and tested (see
  `boursedirect_api/TODO.md`).
- Session persistence: BD already persists cookies via `keyring`;
  `restore_session(username)` and `verify_session()` map directly,
  `capabilities.session_persistence = True`.

## Usage example (consumer side)

```python
from connectors_contract import BrokerConnector, BadCredentialsError


async def report(connector: BrokerConnector) -> None:
    outcome = await connector.login("user", "secret")
    if outcome.status is not LoginStatus.SUCCESS:
        raise BadCredentialsError("login incomplete")
    for account in outcome.accounts:
        positions = await connector.list_positions(account.id)
        print(account.name, len(positions))
```

## Out of scope (for now)

- Order placement / trading actions (neither connector implements them).
- Instrument search and price quotes (Degiro has `productsearch`; BD does
  not — revisit once a verified contract exists).
- Session storage backends (each connector or the application owns that).
- Sync wrappers; the contract is async-only.

## Roadmap

1. Create `pyproject.toml` and the `connectors_contract` package with
   `models.py`, `exceptions.py`, `capabilities.py`, `protocols.py`
   (TDD: model round-trip and protocol conformance tests first).
2. Add a `degiro_api` adapter module mapping `DegiroClient` to
   `BrokerConnector`; verify with mocked-HTTP tests.
3. Add a `boursedirect_api` adapter; mark transactions/cash unsupported
   until verified.
4. Publish both connectors' `capabilities` and keep this README in sync
   with the implemented surface.
