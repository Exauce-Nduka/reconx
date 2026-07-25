"""Interface commune à tous les parsers de ReconX.

Chaque parser transforme un fichier hétérogène en une liste de Transaction
normalisées, via un mapping de colonnes configurable (pas de format imposé
à la source — c'est l'objectif "agnosticisme de format" du cahier des charges).
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path

from reconx.core.models import SourceSystem, Transaction

# Mapping par défaut : nom de colonne attendu -> champ du modèle Transaction.
# Surchargeable par l'appelant si les colonnes source ont des noms différents.
DEFAULT_COLUMN_MAPPING: dict[str, str] = {
    "transaction_id": "transaction_id",
    "timestamp": "timestamp",
    "amount": "amount",
    "currency": "currency",
    "status": "status",
    "fee": "fee",
    "counterparty_ref": "counterparty_ref",
}


class BaseParser(ABC):
    """Classe abstraite : tout nouveau format (XML, SQL export, Parquet...)
    doit implémenter cette interface pour être branché dans le CLI."""

    def __init__(
        self,
        source_system: SourceSystem,
        column_mapping: dict[str, str] | None = None,
    ) -> None:
        self.source_system = source_system
        self.column_mapping = column_mapping or DEFAULT_COLUMN_MAPPING

    @abstractmethod
    def parse(self, path: str | Path) -> list[Transaction]:
        """Lit le fichier et retourne une liste de Transaction validées."""
        raise NotImplementedError

    def _reverse_lookup(self, row: dict) -> dict:
        """Applique le mapping colonnes source -> champs du modèle."""
        mapped = {}
        for target_field, source_col in self.column_mapping.items():
            if source_col in row:
                mapped[target_field] = row[source_col]
        return mapped
