"""Modèles de données du domaine ReconX.

Décisions d'architecture actées :
- Les montants sont typés en Decimal côté modèle (jamais float) pour éviter
  toute erreur d'arrondi sur des calculs financiers. Le moteur (engine.py)
  effectue ses calculs vectorisés en Float64 pour la performance, puis
  reconvertit en Decimal uniquement à la sortie (rapports).
- Un statut non reconnu ne lève jamais d'exception : il est mappé sur
  TransactionStatus.UNKNOWN, cohérent avec l'objectif zero-unhandled-exception.
- raw_payload conserve toujours la ligne source brute, pour l'auditabilité
  (UC-04, exigence réglementaire) et le debug des parsers.
"""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field, field_validator


class SourceSystem(str, Enum):
    CORE_BANKING = "CORE_BANKING"
    TELCO_MOBILE_MONEY = "TELCO_MOBILE_MONEY"
    OTHER = "OTHER"


class TransactionStatus(str, Enum):
    SUCCESS = "SUCCESS"
    PENDING = "PENDING"
    FAILED = "FAILED"
    REVERSED = "REVERSED"
    UNKNOWN = "UNKNOWN"

    @classmethod
    def _missing_(cls, value: object) -> "TransactionStatus":
        # Un statut inconnu dans les données source ne doit jamais faire planter
        # le parsing : on l'isole en UNKNOWN plutôt que de lever une exception.
        return cls.UNKNOWN


class Transaction(BaseModel):
    transaction_id: str
    source_system: SourceSystem
    timestamp: datetime
    amount: Decimal
    currency: str = Field(min_length=3, max_length=3)
    status: TransactionStatus
    fee: Decimal | None = None
    counterparty_ref: str | None = None
    raw_payload: dict[str, Any] = Field(default_factory=dict)

    @field_validator("currency")
    @classmethod
    def _upper_currency(cls, v: str) -> str:
        return v.upper()


class AnomalyType(str, Enum):
    MATCHED = "MATCHED"
    STATUS_MISMATCH = "STATUS_MISMATCH"       # UC-01
    AMOUNT_MISMATCH = "AMOUNT_MISMATCH"       # UC-02
    ORPHAN = "ORPHAN"                         # UC-03
    DUPLICATE_REPLAY = "DUPLICATE_REPLAY"     # UC-03


class Severity(str, Enum):
    INFO = "INFO"
    WARNING = "WARNING"
    CRITICAL = "CRITICAL"


class ReconciliationResult(BaseModel):
    transaction_id: str
    anomaly_type: AnomalyType
    severity: Severity
    source_tx: Transaction | None = None
    target_tx: Transaction | None = None
    amount_delta: Decimal | None = None
    time_delta_seconds: float | None = None
    detail: str = ""


class PairOverride(BaseModel):
    """Surcharge de tolérances pour une paire (source, target) spécifique.
    Absent par défaut ; permet l'extension multi-paires sans casser le moteur."""

    source: SourceSystem
    target: SourceSystem
    time_tolerance_seconds: float | None = None
    amount_tolerance_absolute: float | None = None
    amount_tolerance_relative: float | None = None
    currency_strict: bool | None = None


class DefaultRules(BaseModel):
    time_tolerance_seconds: float = 30.0
    amount_tolerance_absolute: float = 0.50
    amount_tolerance_relative: float = 0.001
    currency_strict: bool = True


class RulesConfig(BaseModel):
    defaults: DefaultRules = Field(default_factory=DefaultRules)
    overrides: list[PairOverride] = Field(default_factory=list)

    def resolve(self, source: SourceSystem, target: SourceSystem) -> DefaultRules:
        """Résout les règles applicables à une paire de systèmes donnée.
        Retourne la surcharge si elle existe, sinon les règles par défaut."""
        for ov in self.overrides:
            if ov.source == source and ov.target == target:
                return DefaultRules(
                    time_tolerance_seconds=ov.time_tolerance_seconds
                    if ov.time_tolerance_seconds is not None
                    else self.defaults.time_tolerance_seconds,
                    amount_tolerance_absolute=ov.amount_tolerance_absolute
                    if ov.amount_tolerance_absolute is not None
                    else self.defaults.amount_tolerance_absolute,
                    amount_tolerance_relative=ov.amount_tolerance_relative
                    if ov.amount_tolerance_relative is not None
                    else self.defaults.amount_tolerance_relative,
                    currency_strict=ov.currency_strict
                    if ov.currency_strict is not None
                    else self.defaults.currency_strict,
                )
        return self.defaults


class ReconciliationSummary(BaseModel):
    total_source: int
    total_target: int
    matched: int
    status_mismatch: int
    amount_mismatch: int
    orphans: int
    duplicates: int
    total_value_source: Decimal
    total_value_target: Decimal
    estimated_financial_impact: Decimal
    success_rate_pct: float
    anomaly_rate_pct: float
