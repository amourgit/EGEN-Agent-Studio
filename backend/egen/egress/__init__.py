# Copyright (c) 2026 CIVITAS. Tous droits réservés.
#
# Ce fichier fait partie d'EGEN Agent Studio. Voir NOTICE pour l'attribution
# à LangConfig (MIT) dont le projet est dérivé.
"""Contrôle des sorties réseau (T4.7)."""

from egen.egress.policy import EgressDenied, EgressPolicy, parse_rule

__all__ = ["EgressDenied", "EgressPolicy", "parse_rule"]
