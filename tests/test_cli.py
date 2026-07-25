from __future__ import annotations

from pathlib import Path

from reconx.cli import main


def test_demo_runs_end_to_end(tmp_path: Path, monkeypatch):
    output = tmp_path / "report.json"
    exit_code = main(["demo", "--output", str(output), "--format", "json"])
    assert exit_code in (0, 1)  # 1 = anomalies critiques détectées, attendu sur le jeu de démo
    assert output.exists()


def test_run_missing_source_returns_error_code(tmp_path: Path):
    exit_code = main(
        [
            "run",
            "--source",
            "does_not_exist.csv",
            "--target",
            "does_not_exist.json",
        ]
    )
    assert exit_code == 2
