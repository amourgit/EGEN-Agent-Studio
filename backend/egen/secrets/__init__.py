# Copyright (c) 2026 CIVITAS. Tous droits réservés.
#
# Ce fichier fait partie d'EGEN Agent Studio. Voir NOTICE pour l'attribution
# à LangConfig (MIT) dont le projet est dérivé.
"""Secrets de la plateforme : port, adaptateurs environnement et fichier, support de ``*_FILE`` (tâche T2.7)."""

from egen.secrets.loader import MARKER, SecretError, load_file_secrets, resolve_file_secrets, secret_names
from egen.secrets.providers import EnvironmentSecretProvider, FileSecretProvider, SecretProviderPort, read_secret_file

__all__ = [
    "MARKER", "EnvironmentSecretProvider", "FileSecretProvider", "SecretError", "SecretProviderPort",
    "load_file_secrets", "read_secret_file", "resolve_file_secrets", "secret_names",
]
