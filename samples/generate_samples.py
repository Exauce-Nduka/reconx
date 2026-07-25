#!/usr/bin/env python3
"""Génère des jeux de données simulés Banque (CSV) et Telco (JSON) avec anomalies
injectées volontairement, pour la démonstration et les tests de performance.

Usage:
    python samples/generate_samples.py --rows 100000
"""

from __future__ import annotations

import argparse
import csv
import json
import random
import uuid
from datetime import datetime, timedelta, timezone

STATUSES = ["SUCCESS", "PENDING", "FAILED"]
CURRENCIES = ["USD", "XOF", "EUR"]


def generate(rows: int, anomaly_rate: float, seed: int = 42):
    random.seed(seed)
    bank_rows = []
    telco_rows = []

    base_time = datetime(2026, 1, 1, tzinfo=timezone.utc)

    for i in range(rows):
        tx_id = f"TX-{uuid.uuid4().hex[:12]}"
        ts = base_time + timedelta(seconds=i * 3, milliseconds=random.randint(0, 500))
        amount = round(random.uniform(5, 5000), 2)
        currency = random.choice(CURRENCIES)
        status = "SUCCESS"

        bank_row = {
            "transaction_id": tx_id,
            "timestamp": ts.isoformat(),
            "amount": amount,
            "currency": currency,
            "status": status,
            "fee": round(amount * 0.01, 2),
            "counterparty_ref": f"WALLET-{random.randint(1000, 9999)}",
        }

        telco_amount = amount
        telco_status = status
        telco_ts = ts + timedelta(seconds=random.uniform(0, 5))
        include_in_telco = True

        roll = random.random()
        if roll < anomaly_rate * 0.35:
            # UC-01: écart de statut (timeout réseau)
            telco_status = random.choice(["PENDING", "FAILED"])
        elif roll < anomaly_rate * 0.70:
            # UC-02: écart de montant/commission
            telco_amount = round(amount - random.uniform(0.5, 3.0), 2)
        elif roll < anomaly_rate * 0.90:
            # UC-03: orpheline (absente côté Telco)
            include_in_telco = False
        # sinon : transaction parfaitement réconciliée

        bank_rows.append(bank_row)

        if include_in_telco:
            telco_rows.append(
                {
                    "transaction_id": tx_id,
                    "timestamp": telco_ts.isoformat(),
                    "amount": telco_amount,
                    "currency": currency,
                    "status": telco_status,
                    "fee": round(telco_amount * 0.01, 2),
                    "counterparty_ref": bank_row["counterparty_ref"],
                }
            )

    # Injecter quelques orphelines côté Telco uniquement + un doublon (rejeu)
    for _ in range(max(1, rows // 5000)):
        tx_id = f"TX-{uuid.uuid4().hex[:12]}"
        telco_rows.append(
            {
                "transaction_id": tx_id,
                "timestamp": (base_time + timedelta(seconds=random.randint(0, rows * 3))).isoformat(),
                "amount": round(random.uniform(5, 500), 2),
                "currency": "USD",
                "status": "SUCCESS",
                "fee": 0.5,
                "counterparty_ref": "WALLET-0000",
            }
        )

    if bank_rows:
        dup = dict(bank_rows[0])
        dup["timestamp"] = (datetime.fromisoformat(dup["timestamp"]) + timedelta(hours=5)).isoformat()
        bank_rows.append(dup)

    return bank_rows, telco_rows


def write_csv(rows: list[dict], path: str) -> None:
    if not rows:
        return
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def write_json(rows: list[dict], path: str) -> None:
    with open(path, "w", encoding="utf-8") as f:
        json.dump(rows, f, indent=2)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Générateur de samples ReconX")
    parser.add_argument("--rows", type=int, default=1000, help="Nombre de transactions de base")
    parser.add_argument("--anomaly-rate", type=float, default=0.05, help="Proportion d'anomalies injectées")
    parser.add_argument("--out-dir", type=str, default="samples")
    args = parser.parse_args()

    bank, telco = generate(args.rows, args.anomaly_rate)
    write_csv(bank, f"{args.out_dir}/bank_transactions.csv")
    write_json(telco, f"{args.out_dir}/telco_transactions.json")
    print(f"Généré : {len(bank)} lignes banque, {len(telco)} lignes telco -> {args.out_dir}/")
