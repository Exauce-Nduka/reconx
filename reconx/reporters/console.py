"""Affichage terminal des résultats via Rich."""

from __future__ import annotations

from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from reconx.core.models import AnomalyType, ReconciliationResult, ReconciliationSummary

SEVERITY_COLORS = {"INFO": "green", "WARNING": "yellow", "CRITICAL": "bold red"}


def render_summary(summary: ReconciliationSummary, console: Console | None = None) -> None:
    console = console or Console()
    table = Table(title="Synthèse de réconciliation ReconX", show_header=True, header_style="bold cyan")
    table.add_column("Indicateur")
    table.add_column("Valeur", justify="right")

    table.add_row("Transactions source", str(summary.total_source))
    table.add_row("Transactions cible", str(summary.total_target))
    table.add_row("Correspondances (MATCHED)", str(summary.matched))
    table.add_row("Écarts de statut", str(summary.status_mismatch))
    table.add_row("Écarts de montant", str(summary.amount_mismatch))
    table.add_row("Orphelines", str(summary.orphans))
    table.add_row("Doublons / rejeu", str(summary.duplicates))
    table.add_row("Taux de succès", f"{summary.success_rate_pct}%")
    table.add_row("Taux d'anomalie", f"{summary.anomaly_rate_pct}%")
    table.add_row("Impact financier estimé", f"{summary.estimated_financial_impact}")

    console.print(table)


def render_anomalies(results: list[ReconciliationResult], console: Console | None = None, limit: int = 50) -> None:
    console = console or Console()
    anomalies = [r for r in results if r.anomaly_type != AnomalyType.MATCHED]

    if not anomalies:
        console.print(Panel("Aucune anomalie détectée.", style="bold green"))
        return

    table = Table(title=f"Anomalies détectées ({len(anomalies)})", show_header=True, header_style="bold magenta")
    table.add_column("Transaction ID")
    table.add_column("Type")
    table.add_column("Sévérité")
    table.add_column("Détail")

    for r in anomalies[:limit]:
        color = SEVERITY_COLORS.get(r.severity.value, "white")
        table.add_row(
            r.transaction_id,
            r.anomaly_type.value,
            f"[{color}]{r.severity.value}[/{color}]",
            r.detail,
        )

    console.print(table)
    if len(anomalies) > limit:
        console.print(f"[dim]... {len(anomalies) - limit} anomalies supplémentaires non affichées (voir export JSON)[/dim]")
