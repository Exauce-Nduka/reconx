"""Parser JSON / NDJSON."""

from __future__ import annotations

import json
from pathlib import Path

from pydantic import ValidationError

from reconx.core.exceptions import ParsingError
from reconx.core.models import Transaction
from reconx.parsers.base import BaseParser


class JSONParser(BaseParser):
    def parse(self, path: str | Path) -> list[Transaction]:
        path = Path(path)
        if not path.exists():
            raise ParsingError(f"Fichier introuvable : {path}")

        try:
            raw_text = path.read_text(encoding="utf-8")
        except Exception as exc:  # noqa: BLE001
            raise ParsingError(f"Impossible de lire {path} : {exc}") from exc

        rows: list[dict]
        stripped = raw_text.strip()

        try:
            if stripped.startswith("["):
                rows = json.loads(stripped)
            else:
                # NDJSON : une transaction JSON par ligne
                rows = [json.loads(line) for line in stripped.splitlines() if line.strip()]
        except json.JSONDecodeError as exc:
            raise ParsingError(f"JSON invalide dans {path} : {exc}") from exc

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
            raise ParsingError(
                f"Aucune transaction valide dans {path}. Vérifiez le mapping de colonnes. "
                f"Premières erreurs : {errors[:3]}"
            )

        return transactions
