"""Interface en ligne de commande de ReconX."""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

from rich.console import Console

from reconx import __version__
from reconx.core.engine import ReconEngine
from reconx.core.exceptions import ReconXError
from reconx.core.models import SourceSystem
from reconx.parsers.csv_parser import CSVParser
from reconx.parsers.json_parser import JSONParser
from reconx.reporters.console import render_anomalies, render_summary
from reconx.reporters.html import write_html_report
from reconx.reporters.json_reporter import write_json_report
from reconx.utils.logger import get_logger
from reconx.utils.validator import load_rules

console = Console()
logger = get_logger()


def _parser_for(path: Path):
    suffix = path.suffix.lower()
    if suffix in (".csv", ".tsv"):
        return CSVParser
    if suffix in (".json", ".ndjson"):
        return JSONParser
    raise ReconXError(f"Format de fichier non supporté : {suffix}")


def cmd_run(args: argparse.Namespace) -> int:
    source_path = Path(args.source)
    target_path = Path(args.target)

    rules = load_rules(args.rules)

    source_parser = _parser_for(source_path)(source_system=SourceSystem.CORE_BANKING)
    target_parser = _parser_for(target_path)(source_system=SourceSystem.TELCO_MOBILE_MONEY)

    console.print(f"[cyan]ReconX v{__version__}[/cyan] — chargement des fichiers...")
    t0 = time.perf_counter()

    source_txs = source_parser.parse(source_path)
    target_txs = target_parser.parse(target_path)

    engine = ReconEngine(rules=rules)
    results = engine.reconcile(source_txs, target_txs)
    summary = engine.summarize(results)

    elapsed = time.perf_counter() - t0
    console.print(f"[dim]Traitement de {len(source_txs) + len(target_txs)} lignes en {elapsed:.2f}s[/dim]\n")

    render_summary(summary, console)
    console.print()
    render_anomalies(results, console)

    if args.output:
        out_path = Path(args.output)
        if args.format == "html":
            write_html_report(results, summary, out_path)
        else:
            write_json_report(results, summary, out_path)
        console.print(f"\n[green]Rapport écrit dans {out_path}[/green]")

    has_critical = any(r.severity.value == "CRITICAL" for r in results)
    return 1 if has_critical else 0


def cmd_demo(args: argparse.Namespace) -> int:
    base = Path(__file__).resolve().parent.parent / "samples"
    bank_csv = base / "bank_transactions.csv"
    telco_json = base / "telco_transactions.json"

    if not bank_csv.exists() or not telco_json.exists():
        console.print("[yellow]Samples introuvables, génération en cours...[/yellow]")
        sys.path.insert(0, str(base))
        from generate_samples import generate, write_csv, write_json  # type: ignore

        bank, telco = generate(rows=2000, anomaly_rate=0.08)
        write_csv(bank, str(bank_csv))
        write_json(telco, str(telco_json))

    demo_args = argparse.Namespace(
        source=str(bank_csv),
        target=str(telco_json),
        rules=None,
        output=args.output,
        format=args.format,
    )
    return cmd_run(demo_args)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="reconx", description="Moteur universel de réconciliation de transactions.")
    parser.add_argument("--version", action="version", version=f"ReconX {__version__}")
    subparsers = parser.add_subparsers(dest="command", required=True)

    run_p = subparsers.add_parser("run", help="Réconcilie deux fichiers de transactions.")
    run_p.add_argument("--source", required=True, help="Fichier source (Core Banking)")
    run_p.add_argument("--target", required=True, help="Fichier cible (Telco / Mobile Money)")
    run_p.add_argument("--rules", default=None, help="Chemin vers rules.yaml (optionnel)")
    run_p.add_argument("--output", default=None, help="Chemin de sortie du rapport")
    run_p.add_argument("--format", choices=["json", "html"], default="json", help="Format du rapport de sortie")
    run_p.set_defaults(func=cmd_run)

    demo_p = subparsers.add_parser("demo", help="Exécute une démonstration avec des jeux de données simulés.")
    demo_p.add_argument("--output", default="reconx_demo_report.json", help="Chemin de sortie du rapport")
    demo_p.add_argument("--format", choices=["json", "html"], default="json")
    demo_p.set_defaults(func=cmd_demo)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except ReconXError as exc:
        console.print(f"[bold red]Erreur ReconX :[/bold red] {exc}")
        return 2
    except Exception as exc:  # noqa: BLE001 — objectif zero-unhandled-exception au niveau CLI
        console.print(f"[bold red]Erreur inattendue :[/bold red] {exc}")
        return 3


if __name__ == "__main__":
    sys.exit(main())
