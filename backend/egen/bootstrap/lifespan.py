# Copyright (c) 2026 CIVITAS. Tous droits réservés.
#
# Ce fichier fait partie d'EGEN Agent Studio. Voir NOTICE pour l'attribution
# à LangConfig (MIT) dont le projet est dérivé.
"""Démarrage et arrêt des fonctions de fond selon le rôle (tâche T2.5).

Pour le rôle ``all``, c'est le démarrage d'origine de LangConfig (``main.lifespan``) qui s'exécute, sans aucun changement.
Pour les autres rôles, cette séquence reprend **les mêmes appels, dans le même ordre**, en ne gardant que les fonctions
du rôle. Comme dans l'original, l'échec d'une étape est journalisé et n'empêche pas le démarrage, **sauf en démarrage strict**
(``EGEN_STRICT_STARTUP``, vrai par défaut en staging et production) où l'échec d'une fonction critique arrête le démarrage (T2.6).
"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import AsyncIterator, Awaitable, Callable, Sequence
from contextlib import asynccontextmanager
from dataclasses import dataclass

from egen.bootstrap.roles import Feature, Role, enabled
from egen.config import effective_env, strict_startup_enabled

logger = logging.getLogger("egen.bootstrap")

Action = Callable[[], Awaitable[None]]


@dataclass(frozen=True)
class Step:
    name: str
    feature: Feature
    start: Action | None = None
    stop: Action | None = None
    optional_import: bool = False  # un paquet absent est signalé en information, pas en avertissement


# --------------------------- Actions (mêmes appels que main.lifespan) ---------------------------


async def _start_database() -> None:
    from db.database import async_init_db

    await async_init_db()


async def _stop_database() -> None:
    from db.database import dispose_engines

    await dispose_engines()


async def _start_checkpointer() -> None:
    from core.workflows.checkpointing.manager import setup_checkpointing

    await setup_checkpointing()


async def _stop_checkpointer() -> None:
    from core.workflows.checkpointing.manager import cleanup_checkpointing

    await cleanup_checkpointing()


async def _start_mcp() -> None:
    from services.mcp_manager import get_mcp_manager

    await get_mcp_manager()


async def _stop_mcp() -> None:
    from services.mcp_manager import _mcp_manager

    if _mcp_manager:
        await _mcp_manager.shutdown()


async def _start_chat_sessions() -> None:
    from services.chat_session_manager import start_session_manager

    await start_session_manager()


async def _stop_chat_sessions() -> None:
    from services.chat_session_manager import stop_session_manager

    await stop_session_manager()


async def _load_task_handlers() -> None:
    """Enregistre les gestionnaires de tâches.

    ``task_queue.enqueue`` refuse un type de tâche dont le gestionnaire n'est pas enregistré **dans le processus qui met en file**.
    Dans l'original, seul le démarrage des travailleurs faisait cet import : un processus sans travailleurs (API, planificateur)
    ne pouvait donc rien mettre en file (constat de T2.5).
    """
    import core.task_handlers  # noqa: F401


async def _start_task_workers() -> None:
    import core.task_handlers  # noqa: F401  (enregistre les gestionnaires par décorateurs)
    from core.task_queue import task_queue

    task_queue.start_workers(num_workers=2)


async def _stop_task_workers() -> None:
    from core.task_queue import task_queue

    await task_queue.shutdown(timeout=30)


async def _start_connector_health() -> None:
    from egen.connectors import health

    await health.start()


async def _stop_connector_health() -> None:
    from egen.connectors import health

    await health.stop()


async def _start_scheduler() -> None:
    from services.scheduler_service import start_scheduler

    await start_scheduler()


async def _stop_scheduler() -> None:
    from services.scheduler_service import stop_scheduler

    await stop_scheduler()


async def _start_file_watcher() -> None:
    from services.triggers.file_watcher import start_file_watchers

    await start_file_watchers()


async def _stop_file_watcher() -> None:
    from services.triggers.file_watcher import stop_file_watchers

    await stop_file_watchers()


async def _stop_codex() -> None:
    from services.codex_harness import codex_harness

    await asyncio.to_thread(codex_harness.shutdown)


# Ordre de démarrage de l'original ; l'ordre d'arrêt est celui de l'original (voir SHUTDOWN_ORDER).
STEPS: tuple[Step, ...] = (
    Step("database", Feature.DATABASE, _start_database, _stop_database),
    Step("task_handlers", Feature.TASK_HANDLERS, _load_task_handlers, None),
    Step("checkpointer", Feature.CHECKPOINTER, _start_checkpointer, _stop_checkpointer),
    Step("mcp", Feature.MCP, _start_mcp, _stop_mcp),
    Step("chat_sessions", Feature.CHAT_SESSIONS, _start_chat_sessions, _stop_chat_sessions),
    Step("task_workers", Feature.TASK_WORKERS, _start_task_workers, _stop_task_workers),
    Step("scheduler", Feature.SCHEDULER, _start_scheduler, _stop_scheduler),
    Step("connector-health", Feature.SCHEDULER, _start_connector_health, _stop_connector_health),
    Step("file_watcher", Feature.FILE_WATCHER, _start_file_watcher, _stop_file_watcher, optional_import=True),
    Step("codex_harness", Feature.CODEX_HARNESS, None, _stop_codex),
)

# Fonctions dont l'échec d'initialisation empêche le démarrage en mode strict (EGEN_STRICT_STARTUP).
CRITICAL_FEATURES = frozenset({Feature.DATABASE, Feature.TASK_HANDLERS, Feature.CHECKPOINTER, Feature.TASK_WORKERS, Feature.SCHEDULER})

SHUTDOWN_ORDER: tuple[str, ...] = (
    "codex_harness",
    "file_watcher",
    "scheduler",
    "task_workers",
    "chat_sessions",
    "checkpointer",
    "mcp",
    "database",
)


def steps_for(role: Role, steps: Sequence[Step] = STEPS) -> tuple[list[Step], list[Step]]:
    """Retourne (étapes de démarrage, étapes d'arrêt) pour un rôle, chacune dans son ordre."""
    selected = [s for s in steps if enabled(s.feature, role)]
    by_name = {s.name: s for s in selected}
    startup = [s for s in selected if s.start is not None]
    shutdown = [by_name[n] for n in SHUTDOWN_ORDER if n in by_name and by_name[n].stop is not None]
    return startup, shutdown


def build_lifespan(role: Role, steps: Sequence[Step] = STEPS, strict: bool | None = None):
    """Construit le gestionnaire de cycle de vie FastAPI d'un rôle.

    ``strict`` : si vrai, l'échec d'une fonction critique arrête le démarrage ; ``None`` : décidé au démarrage
    d'après ``EGEN_STRICT_STARTUP`` et ``ENVIRONMENT``.
    """
    startup, shutdown = steps_for(role, steps)

    @asynccontextmanager
    async def lifespan(_app) -> AsyncIterator[None]:
        strict_now = strict_startup_enabled(effective_env()) if strict is None else strict
        logger.info("Démarrage du rôle « %s » (démarrage strict : %s) : %s", role.value, "oui" if strict_now else "non", ", ".join(s.name for s in startup) or "aucune fonction de fond")
        for step in startup:
            try:
                await step.start()
                logger.info("Étape démarrée : %s", step.name)
            except ImportError as exc:
                if strict_now and step.feature in CRITICAL_FEATURES:
                    logger.error("Étape critique %s impossible (paquet absent) : %s. Démarrage refusé.", step.name, exc)
                    raise
                level = logger.info if step.optional_import else logger.warning
                level("Étape %s non démarrée (paquet absent) : %s", step.name, exc)
            except Exception as exc:  # noqa: BLE001
                if strict_now and step.feature in CRITICAL_FEATURES:
                    logger.error("Échec de l'étape critique %s : %s. Démarrage refusé (EGEN_STRICT_STARTUP).", step.name, exc)
                    raise
                logger.error("Échec de l'étape %s : %s. Le rôle continue sans elle.", step.name, exc)
        logger.info("Rôle « %s » démarré", role.value)
        yield
        logger.info("Arrêt du rôle « %s »", role.value)
        for step in shutdown:
            try:
                await step.stop()
                logger.info("Étape arrêtée : %s", step.name)
            except Exception as exc:  # noqa: BLE001
                logger.error("Erreur à l'arrêt de l'étape %s : %s", step.name, exc)
        logger.info("Arrêt du rôle « %s » terminé", role.value)

    return lifespan
