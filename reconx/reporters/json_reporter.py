"""Export JSON normalisé, prêt pour ingestion SIEM (Splunk/Elastic) ou API."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from reconx.core.models import ReconciliationResult, ReconciliationSummary


def _default(obj):
    if hasattr(obj, "model_dump"):
        return obj.model_dump(mode="json")
    if hasattr(obj, "isoformat"):
        return obj.isoformat()
    return str(obj)


def write_json_report(
    results: list[ReconciliationResult],
    summary: ReconciliationSummary,
    output_path: str | Path,
) -> Path:
    output_path = Path(output_path)
    payload = {
        "report_generated_at": datetime.now(timezone.utc).isoformat(),
        "tool": "reconx",
        "summary": summary.model_dump(mode="json"),
        "anomalies": [
            r.model_dump(mode="json") for r in results if r.anomaly_type.value != "MATCHED"
        ],
        "results_count": len(results),
    }
    output_path.write_text(json.dumps(payload, indent=2, default=_default, ensure_ascii=False), encoding="utf-8")
    return output_path
