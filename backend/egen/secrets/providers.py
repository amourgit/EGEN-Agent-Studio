# Copyright (c) 2026 CIVITAS. Tous droits réservés.
#
# Ce fichier fait partie d'EGEN Agent Studio. Voir NOTICE pour l'attribution
# à LangConfig (MIT) dont le projet est dérivé.
"""``SecretProviderPort`` et ses deux adaptateurs (environnement, fichier).

Aucun message d'erreur de ce module ne contient la valeur d'un secret.
"""

from __future__ import annotations

import os
import stat
from collections.abc import Mapping
from typing import Protocol

FILE_SUFFIX = "_FILE"
MAX_SECRET_BYTES = 64 * 1024


class SecretError(RuntimeError):
    """Secret déclaré mais inutilisable."""


class SecretProviderPort(Protocol):
    """Source de secrets. ``None`` : cette source ne connaît pas le secret. ``SecretError`` : il est déclaré mais illisible."""

    def get(self, name: str) -> str | None: ...


class EnvironmentSecretProvider:
    def __init__(self, environ: Mapping[str, str] | None = None) -> None:
        self._environ = os.environ if environ is None else environ

    def get(self, name: str) -> str | None:
        return self._environ.get(name) or None


class FileSecretProvider:
    """Lit le fichier désigné par ``<NOM>_FILE`` (secrets Docker, Kubernetes, gestionnaire externe monté en volume)."""

    def __init__(self, environ: Mapping[str, str] | None = None) -> None:
        self._environ = os.environ if environ is None else environ

    def get(self, name: str) -> str | None:
        path = self._environ.get(name + FILE_SUFFIX, "").strip()
        return read_secret_file(name, path) if path else None


def read_secret_file(name: str, path: str) -> str:
    variable = name + FILE_SUFFIX
    if not os.path.isabs(path):
        raise SecretError(f"{variable} doit être un chemin absolu.")
    try:
        # O_NONBLOCK : un tube nommé ne doit pas bloquer le démarrage avant le contrôle du type.
        descriptor = os.open(path, os.O_RDONLY | getattr(os, "O_NONBLOCK", 0))
        with os.fdopen(descriptor, "rb") as handle:
            if not stat.S_ISREG(os.fstat(handle.fileno()).st_mode):
                raise SecretError(f"{variable} ({path}) n'est pas un fichier ordinaire.")
            raw = handle.read(MAX_SECRET_BYTES + 1)
    except OSError as exc:
        raise SecretError(f"{variable} : fichier illisible ({path} : {exc.strerror}).") from None
    if len(raw) > MAX_SECRET_BYTES:
        raise SecretError(f"{variable} ({path}) dépasse {MAX_SECRET_BYTES} octets.")
    try:
        value = raw.decode("utf-8").rstrip("\r\n")
    except UnicodeDecodeError:
        raise SecretError(f"{variable} ({path}) n'est pas un texte UTF-8.") from None
    if not value.strip():
        raise SecretError(f"{variable} ({path}) est vide.")
    if any(c in value for c in "\0\r\n"):
        raise SecretError(f"{variable} ({path}) doit contenir une seule ligne.")
    return value
