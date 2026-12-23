# Copyright (c) 2026 CIVITAS. Tous droits réservés.
#
# Ce fichier fait partie d'EGEN Agent Studio. Voir NOTICE pour l'attribution
# à LangConfig (MIT) dont le projet est dérivé.
"""Exports du paquet de démarrage par rôle."""

from egen.bootstrap.app import apply_role_to_app
from egen.bootstrap.roles import ROLE_ENV_VAR, Feature, Role, RoleSpec, current_role, enabled, parse_role, spec_for

__all__ = [
    "ROLE_ENV_VAR",
    "Feature",
    "Role",
    "RoleSpec",
    "apply_role_to_app",
    "current_role",
    "enabled",
    "parse_role",
    "spec_for",
]
