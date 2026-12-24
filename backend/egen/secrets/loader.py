# Copyright (c) 2026 CIVITAS. Tous droits réservés.
#
# Ce fichier fait partie d'EGEN Agent Studio. Voir NOTICE pour l'attribution
# à LangConfig (MIT) dont le projet est dérivé.
"""Résolution des variables ``*_FILE`` au démarrage (ADR-025).

Le code issu de LangConfig lit ses secrets dans ``os.environ``. La valeur lue dans le fichier y est donc placée **dans le
processus**, avant toute lecture : elle n'apparaît ni dans la configuration du conteneur (``docker inspect``) ni dans
l'environnement initial du processus. Les sous-processus, eux, en héritent (purge prévue par T4.8).
"""

from __future__ import annotations

import os
from collections.abc import Mapping, MutableMapping

from egen.secrets.providers import FILE_SUFFIX, FileSecretProvider, SecretError

# Noms des variables remplies depuis un fichier : distingue notre valeur d'une valeur fournie en clair.
MARKER = "EGEN_SECRETS_FROM_FILE"

__all__ = ["MARKER", "SecretError", "load_file_secrets", "resolve_file_secrets", "secret_names"]


def secret_names() -> tuple[str, ...]:
    """Secrets qui acceptent ``_FILE`` (les variables « docker » gèrent leur propre ``_FILE``)."""
    from egen.config.variables import VARIABLES

    return tuple(v.name for v in VARIABLES if v.secret and v.owner != "docker")


def resolve_file_secrets(env: Mapping[str, str]) -> tuple[dict[str, str], list[str]]:
    """Retourne une copie de ``env`` avec les secrets lus, et la liste de **toutes** les erreurs."""
    values = dict(env)
    provider = FileSecretProvider(env)
    marked = {n for n in env.get(MARKER, "").split(",") if n}
    errors: list[str] = []
    for name in secret_names():
        try:
            value = provider.get(name)
        except SecretError as exc:
            errors.append(str(exc))
            continue
        if value is None:
            continue
        current = env.get(name, "")
        if current and not (name in marked and current == value):
            errors.append(f"{name} et {name}{FILE_SUFFIX} sont tous deux définis : n'en garder qu'un.")
            continue
        values[name] = value
        marked.add(name)
    if marked:
        values[MARKER] = ",".join(sorted(marked))
    return values, errors


def load_file_secrets(environ: MutableMapping[str, str] | None = None) -> None:
    """Place dans l'environnement du processus les secrets fournis par fichier. Idempotent.

    Lève ``SecretError`` dans tous les modes : un secret déclaré mais illisible ne doit jamais laisser la place à une
    valeur par défaut (clé de chiffrement publique, identifiants de base publics).
    """
    target = os.environ if environ is None else environ
    values, errors = resolve_file_secrets(target)
    if errors:
        raise SecretError("Secrets invalides :\n" + "\n".join(f"  - {e}" for e in errors))
    for key, value in values.items():
        if target.get(key) != value:
            target[key] = value
