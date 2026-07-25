from __future__ import annotations

import json
from pathlib import Path

import pytest

from reconx.core.exceptions import ParsingError
from reconx.core.models import SourceSystem
from reconx.parsers.csv_parser import CSVParser
from reconx.parsers.json_parser import JSONParser


def test_csv_parser_valid(tmp_path: Path):
    csv_content = (
        "transaction_id,timestamp,amount,currency,status,fee,counterparty_ref\n"
        "TX-1,2026-01-01T12:00:00Z,100.00,USD,SUCCESS,1.00,WALLET-1\n"
    )
    f = tmp_path / "bank.csv"
    f.write_text(csv_content)

    parser = CSVParser(source_system=SourceSystem.CORE_BANKING)
    txs = parser.parse(f)

    assert len(txs) == 1
    assert txs[0].transaction_id == "TX-1"
    assert txs[0].source_system == SourceSystem.CORE_BANKING


def test_csv_parser_missing_file():
    parser = CSVParser(source_system=SourceSystem.CORE_BANKING)
    with pytest.raises(ParsingError):
        parser.parse("does_not_exist.csv")


def test_json_parser_valid(tmp_path: Path):
    data = [
        {
            "transaction_id": "TX-2",
            "timestamp": "2026-01-01T12:00:05Z",
            "amount": 100.0,
            "currency": "USD",
            "status": "SUCCESS",
            "fee": 1.0,
            "counterparty_ref": "WALLET-1",
        }
    ]
    f = tmp_path / "telco.json"
    f.write_text(json.dumps(data))

    parser = JSONParser(source_system=SourceSystem.TELCO_MOBILE_MONEY)
    txs = parser.parse(f)

    assert len(txs) == 1
    assert txs[0].status.value == "SUCCESS"


def test_json_parser_unknown_status_does_not_crash(tmp_path: Path):
    data = [
        {
            "transaction_id": "TX-3",
            "timestamp": "2026-01-01T12:00:05Z",
            "amount": 50.0,
            "currency": "USD",
            "status": "WEIRD_STATUS_NOT_IN_ENUM",
            "fee": 0.5,
        }
    ]
    f = tmp_path / "telco_weird.json"
    f.write_text(json.dumps(data))

    parser = JSONParser(source_system=SourceSystem.TELCO_MOBILE_MONEY)
    txs = parser.parse(f)

    assert txs[0].status.value == "UNKNOWN"
