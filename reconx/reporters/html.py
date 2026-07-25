"""Générateur de rapport HTML autonome (pas de dépendance CDN, consultable hors-ligne)."""

from __future__ import annotations

from pathlib import Path

from jinja2 import Template

from reconx.core.models import AnomalyType, ReconciliationResult, ReconciliationSummary

_TEMPLATE = """
<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="UTF-8">
<title>Rapport ReconX</title>
<style>
  body { font-family: -apple-system, Segoe UI, Arial, sans-serif; margin: 2rem; background: #0f1117; color: #e6e6e6; }
  h1 { color: #4dd0e1; }
  .cards { display: flex; gap: 1rem; flex-wrap: wrap; margin-bottom: 2rem; }
  .card { background: #1a1d29; border-radius: 8px; padding: 1rem 1.5rem; min-width: 160px; }
  .card .value { font-size: 1.8rem; font-weight: bold; }
  .card .label { font-size: 0.85rem; color: #9aa0ab; }
  table { width: 100%; border-collapse: collapse; margin-top: 1rem; }
  th, td { text-align: left; padding: 0.5rem 0.75rem; border-bottom: 1px solid #2a2d3a; font-size: 0.9rem; }
  th { background: #1a1d29; }
  .CRITICAL { color: #ff5c5c; font-weight: bold; }
  .WARNING { color: #ffca5c; }
  .INFO { color: #6ee7a4; }
  footer { margin-top: 2rem; color: #6b7280; font-size: 0.8rem; }
</style>
</head>
<body>
  <h1>Rapport de réconciliation — ReconX</h1>
  <p>Généré le {{ generated_at }}</p>

  <div class="cards">
    <div class="card"><div class="value">{{ summary.total_source }}</div><div class="label">Transactions source</div></div>
    <div class="card"><div class="value">{{ summary.total_target }}</div><div class="label">Transactions cible</div></div>
    <div class="card"><div class="value">{{ summary.matched }}</div><div class="label">Correspondances</div></div>
    <div class="card"><div class="value">{{ summary.success_rate_pct }}%</div><div class="label">Taux de succès</div></div>
    <div class="card"><div class="value">{{ summary.anomaly_rate_pct }}%</div><div class="label">Taux d'anomalie</div></div>
    <div class="card"><div class="value">{{ summary.estimated_financial_impact }}</div><div class="label">Impact financier estimé</div></div>
  </div>

  <h2>Anomalies ({{ anomalies|length }})</h2>
  <table>
    <tr><th>Transaction ID</th><th>Type</th><th>Sévérité</th><th>Détail</th></tr>
    {% for r in anomalies %}
    <tr>
      <td>{{ r.transaction_id }}</td>
      <td>{{ r.anomaly_type }}</td>
      <td class="{{ r.severity }}">{{ r.severity }}</td>
      <td>{{ r.detail }}</td>
    </tr>
    {% endfor %}
  </table>

  <footer>Rapport généré par ReconX v{{ version }} — document scellé pour archives de conformité.</footer>
</body>
</html>
"""


def write_html_report(
    results: list[ReconciliationResult],
    summary: ReconciliationSummary,
    output_path: str | Path,
) -> Path:
    from datetime import datetime, timezone

    from reconx import __version__

    output_path = Path(output_path)
    anomalies = [r for r in results if r.anomaly_type != AnomalyType.MATCHED]

    html = Template(_TEMPLATE).render(
        generated_at=datetime.now(timezone.utc).isoformat(),
        summary=summary,
        anomalies=anomalies,
        version=__version__,
    )
    output_path.write_text(html, encoding="utf-8")
    return output_path
