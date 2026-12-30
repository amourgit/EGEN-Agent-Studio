# Copyright (c) 2025 Cade Russell (Ghost Peony)
#
# This source code is licensed under the MIT license found in the
# LICENSE file in the root directory of this source tree.

"""
Encryption Service for Securing Sensitive Data

Handles encryption and decryption of sensitive information like API keys
using Fernet symmetric encryption.
"""
import os
from cryptography.fernet import InvalidToken
import logging

from egen.crypto import keyring, redaction

logger = logging.getLogger(__name__)

DEFAULT_INSECURE_KEY = "langconfig-default-insecure-key-change-me"
SHIPPED_PLACEHOLDER_KEY = "replace-with-a-generated-fernet-key"
INSECURE_KEY_VALUES = {"", DEFAULT_INSECURE_KEY, SHIPPED_PLACEHOLDER_KEY}

class EncryptionService:
    _instance = None
    _fernet = None  # posé à l'initialisation quand une clé est utilisable

    def __new__(cls):
        if cls._instance is None:
            instance = super(EncryptionService, cls).__new__(cls)
            instance._initialize()
            # Only publish the singleton after successful initialization so a
            # failed init (e.g. missing production key) doesn't poison it.
            cls._instance = instance
        return cls._instance

    def _initialize(self):
        """Initialize the encryption key from environment or fall back to a dev-only default."""
        from egen.secrets import load_file_secrets

        load_file_secrets()  # APP_ENCRYPTION_KEY_FILE : jamais de repli silencieux sur la clé publique (T2.7)
        environment = os.getenv("ENVIRONMENT", "development").strip().lower()
        key_str = os.getenv("APP_ENCRYPTION_KEY")

        self._key = None
        self._salt = None
        self._refusal = None
        if (key_str or "").strip() in INSECURE_KEY_VALUES:
            # T4.9 : la clé publique n'est admise qu'en développement **déclaré**.
            message = "APP_ENCRYPTION_KEY must be set to a non-default value unless ENVIRONMENT=development"
            if environment in ("production", "staging"):
                raise RuntimeError(f"APP_ENCRYPTION_KEY must be set to a non-default value in {environment}")
            if os.getenv("ENVIRONMENT", "").strip().lower() != "development":
                self._refusal = message  # refusée au premier usage : l'import reste possible
                return
            logger.warning(
                "=" * 70 + "\n"
                "SECURITY WARNING: APP_ENCRYPTION_KEY is not set (or is the default).\n"
                "Sensitive data is being encrypted with an INSECURE DEFAULT key.\n"
                "Set APP_ENCRYPTION_KEY in the root .env before storing real secrets.\n"
                + "=" * 70
            )
            key_str = DEFAULT_INSECURE_KEY
        self._key = key_str
        self._fernet = keyring.build(key_str)  # sans le sel de l'installation, lu au premier usage

    def keyring(self):
        """Clé actuelle avec le sel de l'installation, puis les anciennes clés (T4.9)."""
        if self._refusal:
            raise RuntimeError(self._refusal)
        if self._salt is None:
            self._salt = keyring.installation_salt()  # reste à None tant que la base n'est pas migrée
        return keyring.build(self._key, self._salt)

    def encrypt(self, data: str) -> str:
        """Encrypt a string value."""
        if not data:
            return data
        try:
            return self.keyring().encrypt(data.encode()).decode()
        except Exception as e:
            logger.error(f"Encryption failed: {e}")
            raise

    def decrypt(self, encrypted_data: str) -> str:
        """Decrypt an encrypted string value."""
        if not encrypted_data:
            return encrypted_data
        try:
            value = self.keyring().decrypt(encrypted_data.encode()).decode()
        except InvalidToken:
            if encrypted_data.startswith("gAAAAA"):
                # Jamais le texte chiffré à la place du secret : il partirait chez le fournisseur.
                logger.error("Decryption failed: unknown key (see APP_ENCRYPTION_KEYS_OLD)")
                return ""
            return encrypted_data  # valeur ancienne enregistrée en clair
        redaction.register(value)
        return value

# Global instance
encryption_service = EncryptionService()
