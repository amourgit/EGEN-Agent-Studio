# Copyright (c) 2026 CIVITAS. Tous droits réservés.
#
# Ce fichier fait partie d'EGEN Agent Studio. Voir NOTICE pour l'attribution
# à LangConfig (MIT) dont le projet est dérivé.
"""Autorisation : portées, classes de risque, journal des décisions (T4.4)."""

from egen.authorization.policy import SCOPES, AuthorizationPort, Decision, ScopePolicy, required_scope, tool_scope

__all__ = ["SCOPES", "AuthorizationPort", "Decision", "ScopePolicy", "required_scope", "tool_scope"]
