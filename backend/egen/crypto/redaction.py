# Copyright (c) 2026 CIVITAS. Tous droits réservés.
#
# Ce fichier fait partie d'EGEN Agent Studio. Voir NOTICE pour l'attribution
# à LangConfig (MIT) dont le projet est dérivé.
"""Masquage des secrets dans les journaux et les événements, et blocage des invites qui en contiennent.

Ce module n'importe rien du reste de la plateforme : il est chargé avant tout journal.
"""

from __future__ import annotations

import logging
import os
import re
from contextvars import ContextVar
from typing import Any

from langchain_core.callbacks import BaseCallbackHandler
from langchain_core.tracers.context import register_configure_hook

MASK = "(masqué)"
MIN_LENGTH = 8
PROMPT_MIN_LENGTH = 12
_NAMES = re.compile(r"(_KEY|_KEYS|_SECRET|_TOKEN|_PASSWORD|WEBHOOK_URL|DATABASE_URL|REDIS_URL)(_OLD)?$|^MCP_SECRET_")
_PATTERNS = tuple(re.compile(p) for p in (
    r"sk-[A-Za-z0-9_-]{16,}", r"egen_[A-Za-z0-9_-]{32,}", r"gh[pousr]_[A-Za-z0-9]{20,}", r"github_pat_[A-Za-z0-9_]{20,}",
    r"AIza[0-9A-Za-z_-]{30,}", r"(?i)(?<=bearer )[A-Za-z0-9._~+/=-]{12,}", r"(?<=://)[^/\s:@'\"]*:[^/\s@'\"]+(?=@)",
))
_registered: set[str] = set()


def register(value: str | None) -> None:
    """Secret connu à l'exécution (déchiffré depuis la base)."""
    if value and len(value) >= MIN_LENGTH and len(_registered) < 1000:
        _registered.add(value)


def known_values() -> list[str]:
    found = set(_registered)
    for name, value in os.environ.items():
        if value and len(value) >= MIN_LENGTH and _NAMES.search(name):
            found.add(value)
    return sorted(found, key=len, reverse=True)


def redact(text: str) -> str:
    for value in known_values():
        if value in text:
            text = text.replace(value, MASK)
    for pattern in _PATTERNS:
        text = pattern.sub(MASK, text)
    return text


def redact_object(value: Any, depth: int = 0) -> Any:
    if isinstance(value, str):
        return redact(value)
    if depth < 8:
        if isinstance(value, dict):
            return {k: redact_object(v, depth + 1) for k, v in value.items()}
        if isinstance(value, list):
            return [redact_object(v, depth + 1) for v in value]
        if isinstance(value, tuple):
            return tuple(redact_object(v, depth + 1) for v in value)
    return value


def install_log_redaction() -> None:
    """Tout texte formaté par ``logging`` (message et trace d'exception) est masqué. Idempotent."""
    if getattr(logging.Formatter.format, "_egen_redacting", False):
        return
    original = logging.Formatter.format

    def format(self, record):  # noqa: A001
        return redact(original(self, record))

    format._egen_redacting = True
    logging.Formatter.format = format


class SecretInPrompt(Exception):
    pass


class _PromptGuard(BaseCallbackHandler):
    """Refuse d'envoyer à un modèle un texte contenant un secret connu de la plateforme."""

    raise_error = True
    run_inline = True

    @staticmethod
    def _check(text: str) -> None:
        if any(len(v) >= PROMPT_MIN_LENGTH and v in text for v in known_values()):
            raise SecretInPrompt("A platform secret was found in a prompt: the model call was blocked.")

    def on_chat_model_start(self, serialized, messages, **kwargs: Any) -> None:
        for batch in messages:
            for message in batch:
                self._check(str(message.content))

    def on_llm_start(self, serialized, prompts, **kwargs: Any) -> None:
        for prompt in prompts:
            self._check(prompt)


_guard: ContextVar[_PromptGuard | None] = ContextVar("egen_prompt_guard", default=_PromptGuard())
register_configure_hook(_guard, inheritable=True)
