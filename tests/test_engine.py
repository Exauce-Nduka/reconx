from __future__ import annotations

from datetime import timedelta
from decimal import Decimal

from reconx.core.engine import ReconEngine
from reconx.core.models import AnomalyType, SourceSystem, TransactionStatus


def test_matched_transaction(tx_factory):
    s_tx = tx_factory(transaction_id="TX-1")
    t_tx = tx_factory(transaction_id="TX-1", source_system=SourceSystem.TELCO_MOBILE_MONEY)

    engine = ReconEngine()
    results = engine.reconcile([s_tx], [t_tx])

    assert len(results) == 1
    assert results[0].anomaly_type == AnomalyType.MATCHED


def test_status_mismatch_uc01(tx_factory):
    s_tx = tx_factory(transaction_id="TX-2", status=TransactionStatus.SUCCESS)
    t_tx = tx_factory(
        transaction_id="TX-2",
        status=TransactionStatus.PENDING,
        source_system=SourceSystem.TELCO_MOBILE_MONEY,
    )

    engine = ReconEngine()
    results = engine.reconcile([s_tx], [t_tx])

    assert results[0].anomaly_type == AnomalyType.STATUS_MISMATCH
    assert results[0].severity.value == "CRITICAL"


def test_amount_mismatch_uc02(tx_factory):
    s_tx = tx_factory(transaction_id="TX-3", amount=Decimal("100.00"))
    t_tx = tx_factory(
        transaction_id="TX-3",
        amount=Decimal("98.50"),
        source_system=SourceSystem.TELCO_MOBILE_MONEY,
    )

    engine = ReconEngine()
    results = engine.reconcile([s_tx], [t_tx])

    assert results[0].anomaly_type == AnomalyType.AMOUNT_MISMATCH
    assert results[0].amount_delta == Decimal("1.50")


def test_orphan_detection_uc03(tx_factory):
    s_tx = tx_factory(transaction_id="TX-4")

    engine = ReconEngine()
    results = engine.reconcile([s_tx], [])

    assert results[0].anomaly_type == AnomalyType.ORPHAN


def test_duplicate_replay_detection_uc03(tx_factory):
    s_tx1 = tx_factory(transaction_id="TX-5")
    s_tx2 = tx_factory(transaction_id="TX-5", amount=Decimal("999.00"))
    s_tx2 = s_tx2.model_copy(update={"timestamp": s_tx2.timestamp + timedelta(hours=3)})

    engine = ReconEngine()
    results = engine.reconcile([s_tx1, s_tx2], [])

    dup_results = [r for r in results if r.anomaly_type == AnomalyType.DUPLICATE_REPLAY]
    assert len(dup_results) == 1


def test_within_tolerance_is_matched(tx_factory):
    s_tx = tx_factory(transaction_id="TX-6", amount=Decimal("100.00"))
    t_tx = tx_factory(
        transaction_id="TX-6",
        amount=Decimal("100.30"),  # sous la tolérance absolue par défaut (0.50)
        source_system=SourceSystem.TELCO_MOBILE_MONEY,
    )

    engine = ReconEngine()
    results = engine.reconcile([s_tx], [t_tx])

    assert results[0].anomaly_type == AnomalyType.MATCHED


def test_empty_inputs_do_not_crash():
    engine = ReconEngine()
    results = engine.reconcile([], [])
    assert results == []
    summary = engine.summarize(results)
    assert summary.total_source == 0
