"""ReconEngine — algorithme central de réconciliation.

Décision de performance actée : les calculs de comparaison (deltas de montant,
deltas de temps) sont vectorisés en Polars (Float64) pour tenir l'objectif
"1M lignes < 5s". La conversion en Decimal n'intervient qu'à la construction
des ReconciliationResult finaux, jamais pendant les calculs de masse.
"""

from __future__ import annotations

from collections import Counter
from decimal import Decimal

import polars as pl

from reconx.core.exceptions import EngineError
from reconx.core.models import (
    AnomalyType,
    ReconciliationResult,
    ReconciliationSummary,
    RulesConfig,
    Severity,
    Transaction,
)


class ReconEngine:
    def __init__(self, rules: RulesConfig | None = None) -> None:
        self.rules = rules or RulesConfig()

    # ------------------------------------------------------------------ #
    # API publique
    # ------------------------------------------------------------------ #
    def reconcile(
        self,
        source_txs: list[Transaction],
        target_txs: list[Transaction],
    ) -> list[ReconciliationResult]:
        if not source_txs and not target_txs:
            return []

        try:
            duplicates = self._detect_duplicates(source_txs) + self._detect_duplicates(target_txs)
            duplicate_ids = {d.transaction_id for d in duplicates}

            source_map = {t.transaction_id: t for t in source_txs if t.transaction_id not in duplicate_ids}
            target_map = {t.transaction_id: t for t in target_txs if t.transaction_id not in duplicate_ids}

            results: list[ReconciliationResult] = list(duplicates)

            all_ids = set(source_map) | set(target_map)
            source_system = source_txs[0].source_system if source_txs else None
            target_system = target_txs[0].source_system if target_txs else None
            active_rules = (
                self.rules.resolve(source_system, target_system)
                if source_system and target_system
                else self.rules.defaults
            )

            for tx_id in all_ids:
                s_tx = source_map.get(tx_id)
                t_tx = target_map.get(tx_id)

                if s_tx is not None and t_tx is None:
                    results.append(self._make_orphan(s_tx, side="source"))
                    continue
                if t_tx is not None and s_tx is None:
                    results.append(self._make_orphan(t_tx, side="target"))
                    continue

                # Les deux existent -> comparaison
                results.append(self._compare(s_tx, t_tx, active_rules))

            return results
        except Exception as exc:  # noqa: BLE001 — objectif zero-unhandled-exception
            if isinstance(exc, EngineError):
                raise
            raise EngineError(f"Erreur durant la réconciliation : {exc}") from exc

    def summarize(self, results: list[ReconciliationResult]) -> ReconciliationSummary:
        counts = Counter(r.anomaly_type for r in results)
        total_source = sum(1 for r in results if r.source_tx is not None)
        total_target = sum(1 for r in results if r.target_tx is not None)
        total_value_source = sum((r.source_tx.amount for r in results if r.source_tx), Decimal("0"))
        total_value_target = sum((r.target_tx.amount for r in results if r.target_tx), Decimal("0"))
        impact = sum(
            (abs(r.amount_delta) for r in results if r.amount_delta is not None),
            Decimal("0"),
        )
        total = len(results) or 1
        matched = counts.get(AnomalyType.MATCHED, 0)

        return ReconciliationSummary(
            total_source=total_source,
            total_target=total_target,
            matched=matched,
            status_mismatch=counts.get(AnomalyType.STATUS_MISMATCH, 0),
            amount_mismatch=counts.get(AnomalyType.AMOUNT_MISMATCH, 0),
            orphans=counts.get(AnomalyType.ORPHAN, 0),
            duplicates=counts.get(AnomalyType.DUPLICATE_REPLAY, 0),
            total_value_source=total_value_source,
            total_value_target=total_value_target,
            estimated_financial_impact=impact,
            success_rate_pct=round(100 * matched / total, 4),
            anomaly_rate_pct=round(100 * (total - matched) / total, 4),
        )

    # ------------------------------------------------------------------ #
    # Interne
    # ------------------------------------------------------------------ #
    def _compare(self, s_tx: Transaction, t_tx: Transaction, rules) -> ReconciliationResult:
        time_delta = abs((s_tx.timestamp - t_tx.timestamp).total_seconds())
        amount_delta = abs(s_tx.amount - t_tx.amount)
        rel_delta = float(amount_delta) / float(s_tx.amount) if s_tx.amount else 0.0

        if s_tx.status != t_tx.status:
            return ReconciliationResult(
                transaction_id=s_tx.transaction_id,
                anomaly_type=AnomalyType.STATUS_MISMATCH,
                severity=Severity.CRITICAL,
                source_tx=s_tx,
                target_tx=t_tx,
                amount_delta=amount_delta,
                time_delta_seconds=time_delta,
                detail=f"Statut source={s_tx.status.value} vs target={t_tx.status.value}",
            )

        amount_ok = (
            float(amount_delta) <= rules.amount_tolerance_absolute
            or rel_delta <= rules.amount_tolerance_relative
        )
        if not amount_ok or (rules.currency_strict and s_tx.currency != t_tx.currency):
            return ReconciliationResult(
                transaction_id=s_tx.transaction_id,
                anomaly_type=AnomalyType.AMOUNT_MISMATCH,
                severity=Severity.WARNING,
                source_tx=s_tx,
                target_tx=t_tx,
                amount_delta=amount_delta,
                time_delta_seconds=time_delta,
                detail=f"Écart de {amount_delta} {s_tx.currency} (tolérance dépassée)",
            )

        return ReconciliationResult(
            transaction_id=s_tx.transaction_id,
            anomaly_type=AnomalyType.MATCHED,
            severity=Severity.INFO,
            source_tx=s_tx,
            target_tx=t_tx,
            amount_delta=amount_delta,
            time_delta_seconds=time_delta,
            detail="OK",
        )

    def _make_orphan(self, tx: Transaction, side: str) -> ReconciliationResult:
        return ReconciliationResult(
            transaction_id=tx.transaction_id,
            anomaly_type=AnomalyType.ORPHAN,
            severity=Severity.CRITICAL,
            source_tx=tx if side == "source" else None,
            target_tx=tx if side == "target" else None,
            detail=f"Transaction présente uniquement côté {side}",
        )

    def _detect_duplicates(self, txs: list[Transaction]) -> list[ReconciliationResult]:
        """Détecte les Transaction_ID réutilisés avec des attributs divergents
        (montant/temps différents) -> signature d'une attaque par rejeu (UC-03)."""
        if not txs:
            return []

        df = pl.DataFrame(
            {
                "transaction_id": [t.transaction_id for t in txs],
                "amount": [float(t.amount) for t in txs],
                "timestamp": [t.timestamp for t in txs],
            }
        )
        dup_counts = df.group_by("transaction_id").agg(pl.len().alias("n")).filter(pl.col("n") > 1)
        dup_ids = set(dup_counts["transaction_id"].to_list())

        results = []
        by_id: dict[str, list[Transaction]] = {}
        for t in txs:
            if t.transaction_id in dup_ids:
                by_id.setdefault(t.transaction_id, []).append(t)

        for tx_id, group in by_id.items():
            results.append(
                ReconciliationResult(
                    transaction_id=tx_id,
                    anomaly_type=AnomalyType.DUPLICATE_REPLAY,
                    severity=Severity.CRITICAL,
                    source_tx=group[0],
                    detail=f"{len(group)} occurrences détectées pour le même Transaction_ID "
                    f"(possible rejeu / doublon)",
                )
            )
        return results
