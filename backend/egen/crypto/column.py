# Copyright (c) 2026 CIVITAS. Tous droits réservés.
#
# Ce fichier fait partie d'EGEN Agent Studio. Voir NOTICE pour l'attribution
# à LangConfig (MIT) dont le projet est dérivé.
"""Colonne chiffrée transparente : écrite chiffrée, relue en clair (les anciennes valeurs en clair restent lisibles)."""

from __future__ import annotations

from sqlalchemy import Text
from sqlalchemy.types import TypeDecorator


class EncryptedText(TypeDecorator):
    impl = Text
    cache_ok = True

    def process_bind_param(self, value, dialect):
        if not value:
            return value
        from services.encryption import encryption_service

        return encryption_service.encrypt(value)

    def process_result_value(self, value, dialect):
        if not value:
            return value
        from services.encryption import encryption_service

        return encryption_service.decrypt(value)
