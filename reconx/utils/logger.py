"""Logger structuré interne.

Règle de sécurité actée dans le cadrage : ne jamais logger de contenu
potentiellement sensible (PII, montants bruts, raw_payload complet).
Seuls les identifiants techniques et messages d'erreur génériques sont loggés.
"""

from __future__ import annotations

import logging
import sys


def get_logger(name: str = "reconx") -> logging.Logger:
    logger = logging.getLogger(name)
    if not logger.handlers:
        handler = logging.StreamHandler(sys.stderr)
        handler.setFormatter(
            logging.Formatter("%(asctime)s [%(levelname)s] %(name)s: %(message)s")
        )
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)
    return logger
