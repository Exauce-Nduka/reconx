"""Chargement et validation du fichier rules.yaml."""

from __future__ import annotations

from pathlib import Path

import yaml
from pydantic import ValidationError

from reconx.core.exceptions import ConfigError
from reconx.core.models import RulesConfig


def load_rules(path: str | Path | None) -> RulesConfig:
    """Charge rules.yaml. Si absent, retourne la configuration par défaut
    (objectif : le CLI fonctionne sans configuration explicite)."""
    if path is None:
        return RulesConfig()

    path = Path(path)
    if not path.exists():
        raise ConfigError(f"Fichier de règles introuvable : {path}")

    try:
        raw = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except yaml.YAMLError as exc:
        raise ConfigError(f"YAML invalide dans {path} : {exc}") from exc

    try:
        return RulesConfig(**raw)
    except ValidationError as exc:
        raise ConfigError(f"Configuration invalide dans {path} : {exc}") from exc
