"""Typed records shared by the simulator, agents, and compliance gate."""
from __future__ import annotations
from dataclasses import dataclass, field
from datetime import date
from enum import Enum

class AssetClass(str, Enum):
    EQUITY = "equity"
    GOV_BOND = "government_bond"
    CORP_BOND = "corporate_bond"
    LIQUID = "liquid_fund"
    GOLD = "gold"
    CASH = "cash"

@dataclass
class Instrument:
    instrument_id: str
    issuer: str
    asset_class: AssetClass
    price_minor: int
    annual_volatility: float
    annual_return: float
    rating: int = 0                 # 1=AAA ... 7=CCC; 0 means not rated
    duration: float = 0.0
    lot_size: int = 1
    liquidity: float = 1.0
    restricted: bool = False

@dataclass
class ClientProfile:
    client_id: str
    risk_band: int
    horizon_days: int
    age: int
    monthly_income_minor: int
    kyc_expiry: date
    exclusions: frozenset[str] = frozenset()
    max_issuer_weight: float = 0.25
    max_instrument_weight: float = 0.35
    max_asset_class_weight: dict[AssetClass, float] = field(default_factory=dict)
    min_credit_rating: int = 5
    max_duration: float = 8.0
    mandate: str = "balanced"
    min_cash_buffer_minor: int = 0
    turnover_cap: float = 0.50
    frequency_cap: int = 20
    min_holding_days: int = 0
    kyc_valid: bool = True

@dataclass
class PortfolioState:
    client_id: str
    cash_minor: int
    quantities: dict[str, int] = field(default_factory=dict)
    last_trade_day: dict[str, int] = field(default_factory=dict)
    trades_today: int = 0
    turnover_today_minor: int = 0
    reserved_withdrawals_minor: int = 0

@dataclass(frozen=True)
class OrderProposal:
    client_id: str
    instrument_id: str
    quantity: int
    day: int
    agent: str = "rebalance"
    rationale: str = ""

@dataclass(frozen=True)
class RuleVerdict:
    rule_id: str
    passed: bool
    reason: str
    inputs: dict[str, object]

@dataclass(frozen=True)
class GateDecision:
    approved: bool
    verdicts: tuple[RuleVerdict, ...]
    order: OrderProposal

@dataclass(frozen=True)
class ClientEvent:
    client_id: str
    day: int
    kind: str
    amount_minor: int = 0
    value: object | None = None
