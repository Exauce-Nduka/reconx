"""Exceptions personnalisées de ReconX.

Toutes les erreurs métier héritent de ReconXError, afin de permettre
au CLI de les intercepter proprement (objectif : zero-unhandled-exception).
"""


class ReconXError(Exception):
    """Exception de base pour toutes les erreurs ReconX."""


class ParsingError(ReconXError):
    """Levée quand un fichier source ne peut pas être parsé ou mappé
    vers le modèle Transaction (colonnes manquantes, format invalide, etc.)."""


class ConfigError(ReconXError):
    """Levée quand rules.yaml est invalide, absent, ou incohérent."""


class EngineError(ReconXError):
    """Levée en cas d'erreur durant le processus de réconciliation lui-même."""
