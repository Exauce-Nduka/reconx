from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal

import pytest

from reconx.core.models import SourceSystem, Transaction, TransactionStatus


def make_tx(**overrides) -> Transaction:
    defaults = dict(
        transaction_id="TX-0001",
        source_system=SourceSystem.CORE_BANKING,
        timestamp=datetime(2026, 1, 1, 12, 0, 0, tzinfo=timezone.utc),
        amount=Decimal("100.00"),
        currency="USD",
        status=TransactionStatus.SUCCESS,
    )
    defaults.update(overrides)
    return Transaction(**defaults)


@pytest.fixture
def tx_factory():
    return make_tx
