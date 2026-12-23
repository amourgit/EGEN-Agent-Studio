# Copyright (c) 2026 CIVITAS. Tous droits réservés.
#
# Ce fichier fait partie d'EGEN Agent Studio. Voir NOTICE pour l'attribution
# à LangConfig (MIT) dont le projet est dérivé.
"""Rôles de processus d'EGEN Agent Studio (tâche T2.5).

Un même code peut tourner sous plusieurs rôles, choisis par la variable d'environnement ``EGEN_ROLE`` :

========== ==============================================================================================
Rôle       Ce que le processus fait
========== ==============================================================================================
all        Tout, comme dans LangConfig d'origine (valeur par défaut : développement et compatibilité)
api        Reçoit les requêtes HTTP, sessions de chat, points de sauvegarde, MCP ; ne traite aucune tâche
worker     Traite les tâches de la file PostgreSQL ; n'expose que les routes de santé
scheduler  Déclenche les planifications et surveille les fichiers ; n'expose que les routes de santé
delivery   Livraison des événements sortants (prévu par T5.7, pas encore implémenté)
migrate    Applique les migrations puis s'arrête (prévu par T2.8, pas encore implémenté)
========== ==============================================================================================

Voir docs/egen/02-ARCHITECTURE-CIBLE.md, section 1.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from enum import Enum

ROLE_ENV_VAR = "EGEN_ROLE"


class Role(str, Enum):
    ALL = "all"
    API = "api"
    WORKER = "worker"
    SCHEDULER = "scheduler"
    DELIVERY = "delivery"
    MIGRATE = "migrate"


class Feature(str, Enum):
    """Fonctions de fond que le démarrage peut activer."""

    DATABASE = "database"
    TASK_HANDLERS = "task_handlers"  # enregistre les gestionnaires de tâches : requis par tout processus qui met une tâche en file
    CHECKPOINTER = "checkpointer"
    MCP = "mcp"
    CHAT_SESSIONS = "chat_sessions"
    TASK_WORKERS = "task_workers"
    SCHEDULER = "scheduler"
    FILE_WATCHER = "file_watcher"
    CODEX_HARNESS = "codex_harness"


@dataclass(frozen=True)
class RoleSpec:
    role: Role
    features: frozenset[Feature]
    full_http: bool  # vrai : toutes les routes ; faux : routes de santé seulement
    implemented: bool = True
    default_port: int = 8780


_ALL_FEATURES = frozenset(Feature)

ROLE_SPECS: dict[Role, RoleSpec] = {
    Role.ALL: RoleSpec(Role.ALL, _ALL_FEATURES, full_http=True),
    Role.API: RoleSpec(
        Role.API,
        frozenset({Feature.DATABASE, Feature.TASK_HANDLERS, Feature.CHECKPOINTER, Feature.MCP, Feature.CHAT_SESSIONS, Feature.CODEX_HARNESS}),
        full_http=True,
    ),
    Role.WORKER: RoleSpec(
        Role.WORKER,
        frozenset({Feature.DATABASE, Feature.TASK_HANDLERS, Feature.CHECKPOINTER, Feature.MCP, Feature.TASK_WORKERS}),
        full_http=False,
        default_port=8781,
    ),
    Role.SCHEDULER: RoleSpec(
        Role.SCHEDULER,
        frozenset({Feature.DATABASE, Feature.TASK_HANDLERS, Feature.SCHEDULER, Feature.FILE_WATCHER}),
        full_http=False,
        default_port=8782,
    ),
    Role.DELIVERY: RoleSpec(Role.DELIVERY, frozenset({Feature.DATABASE}), full_http=False, implemented=False, default_port=8783),
    Role.MIGRATE: RoleSpec(Role.MIGRATE, frozenset(), full_http=False, implemented=False, default_port=8784),
}


def parse_role(value: str | None) -> Role:
    """Convertit une valeur de configuration en rôle ; erreur explicite si elle est inconnue."""
    if value is None or not value.strip():
        return Role.ALL
    try:
        return Role(value.strip().lower())
    except ValueError:
        valid = ", ".join(r.value for r in Role)
        raise ValueError(f"{ROLE_ENV_VAR}={value!r} n'est pas un rôle connu. Valeurs possibles : {valid}.") from None


def current_role() -> Role:
    return parse_role(os.environ.get(ROLE_ENV_VAR))


def spec_for(role: Role | None = None) -> RoleSpec:
    return ROLE_SPECS[role or current_role()]


def enabled(feature: Feature, role: Role | None = None) -> bool:
    return feature in spec_for(role).features
