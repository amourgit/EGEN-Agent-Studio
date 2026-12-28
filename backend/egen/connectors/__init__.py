# Copyright (c) 2026 CIVITAS. Tous droits réservés.
#
# Ce fichier fait partie d'EGEN Agent Studio. Voir NOTICE pour l'attribution
# à LangConfig (MIT) dont le projet est dérivé.
"""Registre des connecteurs (T6.2)."""

from egen.connectors.registry import ConnectorError, ConnectorRegistry, validate_manifest

__all__ = ["ConnectorError", "ConnectorRegistry", "validate_manifest"]
