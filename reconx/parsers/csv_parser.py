"""Parser CSV / TSV, basé sur Polars pour la performance sur gros volumes."""

from __future__ import annotations

from pathlib import Path

import polars as pl
from pydantic import ValidationError

from reconx.core.exceptions import ParsingError
from reconx.core.models import Transaction
from reconx.parsers.base import BaseParser


class CSVParser(BaseParser):
    def parse(self, path: str | Path) -> list[Transaction]:
        path = Path(path)
        if not path.exists():
            raise ParsingError(f"Fichier introuvable : {path}")

        separator = "\t" if path.suffix.lower() == ".tsv" else ","

        try:
            df = pl.read_csv(path, separator=separator, infer_schema_length=10000)
        except Exception as exc:  # noqa: BLE001 — on isole toute erreur de lecture
            raise ParsingError(f"Impossible de lire le CSV {path} : {exc}") from exc

        rows = df.to_dicts()
        transactions: list[Transaction] = []
        errors: list[str] = []

        for i, row in enumerate(rows):
            mapped = self._reverse_lookup(row)
            mapped["source_system"] = self.source_system
            mapped["raw_payload"] = row
            try:
                transactions.append(Transaction(**mapped))
            except ValidationError as exc:
                errors.append(f"Ligne {i}: {exc.errors()[0]['msg']}")

        if errors and len(errors) == len(rows):
            # Aucune ligne n'a pu être parsée : probablement un mapping de colonnes erroné.
            raise ParsingError(
                f"Aucune transaction valide dans {path}. Vérifiez le mapping de colonnes. "
                f"Premières erreurs : {errors[:3]}"
            )

        return transactions
