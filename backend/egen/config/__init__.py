# Copyright (c) 2026 CIVITAS. Tous droits réservés.
#
# Ce fichier fait partie d'EGEN Agent Studio. Voir NOTICE pour l'attribution
# à LangConfig (MIT) dont le projet est dérivé.
"""Configuration de la plateforme : registre des variables et validation au démarrage."""

from egen.config.validate import ConfigError, Report, check_or_raise, effective_env, is_strict, strict_startup_enabled, validate
from egen.config.variables import BY_NAME, VARIABLES, Variable

__all__ = [
    "BY_NAME", "VARIABLES", "ConfigError", "Report", "Variable",
    "check_or_raise", "effective_env", "is_strict", "strict_startup_enabled", "validate",
]
