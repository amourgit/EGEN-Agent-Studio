# Copyright (c) 2026 CIVITAS. Tous droits réservés.
#
# Ce fichier fait partie d'EGEN Agent Studio. Voir NOTICE pour l'attribution
# à LangConfig (MIT) dont le projet est dérivé.
"""Tests des rôles de processus (tâche T2.5)."""

import logging

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from egen.bootstrap import Feature, Role, apply_role_to_app, current_role, enabled, parse_role, spec_for
from egen.bootstrap.__main__ import main as launcher_main
from egen.bootstrap.lifespan import SHUTDOWN_ORDER, STEPS, Step, build_lifespan, steps_for


# ---------------------------------------------------------------- lecture du rôle


def test_default_role_is_all(monkeypatch):
    monkeypatch.delenv("EGEN_ROLE", raising=False)
    assert current_role() is Role.ALL


@pytest.mark.parametrize("value, expected", [("api", Role.API), (" WORKER ", Role.WORKER), ("Scheduler", Role.SCHEDULER), ("", Role.ALL), (None, Role.ALL)])
def test_parse_role(value, expected):
    assert parse_role(value) is expected


def test_unknown_role_is_rejected_with_the_list_of_valid_values():
    with pytest.raises(ValueError) as error:
        parse_role("travailleur")
    message = str(error.value)
    assert "travailleur" in message
    for role in Role:
        assert role.value in message


# ---------------------------------------------------------------- matrice des fonctions


def test_api_role_does_not_process_tasks_or_schedule():
    assert not enabled(Feature.TASK_WORKERS, Role.API)
    assert not enabled(Feature.SCHEDULER, Role.API)
    assert not enabled(Feature.FILE_WATCHER, Role.API)
    assert enabled(Feature.CHAT_SESSIONS, Role.API) and enabled(Feature.CHECKPOINTER, Role.API)
    assert spec_for(Role.API).full_http


def test_worker_role_processes_tasks_and_has_no_full_http():
    assert enabled(Feature.TASK_WORKERS, Role.WORKER)
    assert not enabled(Feature.SCHEDULER, Role.WORKER) and not enabled(Feature.CHAT_SESSIONS, Role.WORKER)
    assert not spec_for(Role.WORKER).full_http


def test_only_scheduler_role_and_all_schedule():
    holders = {role for role in Role if enabled(Feature.SCHEDULER, role)}
    assert holders == {Role.SCHEDULER, Role.ALL}


def test_only_worker_role_and_all_process_tasks():
    holders = {role for role in Role if enabled(Feature.TASK_WORKERS, role)}
    assert holders == {Role.WORKER, Role.ALL}


def test_all_role_enables_every_feature():
    assert all(enabled(feature, Role.ALL) for feature in Feature)


def test_every_role_that_can_enqueue_loads_the_task_handlers():
    # enqueue() refuse un type de tâche sans gestionnaire enregistré dans le processus qui met en file (constat de T2.5)
    for role in (Role.API, Role.WORKER, Role.SCHEDULER, Role.ALL):
        assert enabled(Feature.TASK_HANDLERS, role)


def test_every_feature_has_a_step():
    assert {step.feature for step in STEPS} == set(Feature)


# ---------------------------------------------------------------- adaptation de l'application


def _sample_app() -> FastAPI:
    app = FastAPI()

    @app.get("/")
    def root():
        return {"ok": True}

    @app.get("/health/")
    def health():
        return {"status": "ok"}

    @app.get("/health/detailed")
    def detailed():
        return {"status": "ok"}

    @app.get("/api/workflows/")
    def workflows():
        return []

    @app.post("/api/chat/start")
    def chat():
        return {}

    return app


def test_all_role_leaves_the_app_untouched():
    app = _sample_app()
    routes_before = [r.path for r in app.router.routes]
    lifespan_before = app.router.lifespan_context
    assert apply_role_to_app(app, Role.ALL) is Role.ALL
    assert [r.path for r in app.router.routes] == routes_before
    assert app.router.lifespan_context is lifespan_before


def test_api_role_keeps_every_route_but_replaces_the_lifespan():
    app = _sample_app()
    routes_before = [r.path for r in app.router.routes]
    lifespan_before = app.router.lifespan_context
    apply_role_to_app(app, Role.API)
    assert [r.path for r in app.router.routes] == routes_before
    assert app.router.lifespan_context is not lifespan_before


@pytest.mark.parametrize("role", [Role.WORKER, Role.SCHEDULER])
def test_worker_and_scheduler_expose_health_only(role):
    app = _sample_app()
    apply_role_to_app(app, role)
    client = TestClient(app)
    assert client.get("/").status_code == 200
    assert client.get("/health/").status_code == 200
    assert client.get("/health/detailed").status_code == 200
    assert client.get("/api/workflows/").status_code == 404
    assert client.post("/api/chat/start").status_code == 404
    for path in ("/docs", "/redoc", "/openapi.json"):
        assert client.get(path).status_code == 404


# ---------------------------------------------------------------- séquence de démarrage et d'arrêt


def _recording_steps(journal, failing=None):
    def make(name):
        async def start():
            if name == failing:
                raise RuntimeError("panne simulée")
            journal.append(f"start:{name}")

        async def stop():
            journal.append(f"stop:{name}")

        return start, stop

    steps = []
    for step in STEPS:
        start, stop = make(step.name)
        steps.append(Step(step.name, step.feature, start if step.start else None, stop if step.stop else None, step.optional_import))
    return steps


async def _run(role, steps):
    async with build_lifespan(role, steps)(None):
        pass


@pytest.mark.asyncio
async def test_worker_lifespan_runs_only_the_worker_steps_in_order():
    journal = []
    await _run(Role.WORKER, _recording_steps(journal))
    assert journal == [
        "start:database", "start:task_handlers", "start:checkpointer", "start:mcp", "start:task_workers",
        "stop:task_workers", "stop:checkpointer", "stop:mcp", "stop:database",
    ]


@pytest.mark.asyncio
async def test_scheduler_lifespan_has_no_task_workers_or_chat_sessions():
    journal = []
    await _run(Role.SCHEDULER, _recording_steps(journal))
    started = [e.split(":")[1] for e in journal if e.startswith("start:")]
    assert started == ["database", "task_handlers", "scheduler", "connector-health", "file_watcher"]


@pytest.mark.asyncio
async def test_api_lifespan_starts_sessions_but_no_workers_and_stops_codex_first():
    journal = []
    await _run(Role.API, _recording_steps(journal))
    started = [e.split(":")[1] for e in journal if e.startswith("start:")]
    stopped = [e.split(":")[1] for e in journal if e.startswith("stop:")]
    assert started == ["database", "task_handlers", "checkpointer", "mcp", "chat_sessions"]
    assert stopped[0] == "codex_harness" and stopped[-1] == "database"
    assert "task_workers" not in started + stopped


@pytest.mark.asyncio
async def test_a_failing_step_does_not_prevent_the_others_and_is_logged(caplog):
    journal = []
    with caplog.at_level(logging.ERROR, logger="egen.bootstrap"):
        await _run(Role.WORKER, _recording_steps(journal, failing="checkpointer"))
    assert "start:checkpointer" not in journal
    assert "start:task_workers" in journal and "stop:database" in journal
    assert any("checkpointer" in record.getMessage() and "panne simulée" in record.getMessage() for record in caplog.records)


def test_shutdown_order_lists_known_steps_only():
    assert set(SHUTDOWN_ORDER) <= {step.name for step in STEPS}
    startup, shutdown = steps_for(Role.MIGRATE)
    assert startup == [] and shutdown == []


# ---------------------------------------------------------------- lanceur


def test_launcher_refuses_unknown_role(capsys):
    assert launcher_main(["inconnu"]) == 2
    assert "pas un rôle connu" in capsys.readouterr().err


@pytest.mark.parametrize("role, task", [("delivery", "T5.7")])
def test_launcher_refuses_roles_not_implemented_yet(role, task, capsys):
    assert launcher_main([role]) == 2
    assert task in capsys.readouterr().err


# ---------------------------------------------------------------- application réelle


def test_real_app_is_unchanged_under_the_default_role():
    try:
        import main
    except RuntimeError as error:  # l'importation initialise le modèle d'embeddings (constat F3) : absent de certains environnements
        pytest.skip(f"application non importable dans cet environnement : {error}")

    # Le rôle « all » conserve le démarrage d'origine (FastAPI l'enveloppe), pas celui du paquet egen.
    assert not main.app.router.lifespan_context.__module__.startswith("egen")
    paths = {getattr(r, "path", "") for r in main.app.router.routes}
    assert "/api/workflows/" in paths and "/api/chat/start" in paths and "/health/" in paths


# ---------------------------------------------------------------- sonde de conteneur (T2.2)


@pytest.mark.parametrize(
    ("argv", "environ", "port"),
    [
        (["python", "-m", "egen.bootstrap", "all"], {}, 8780),
        (["python", "-m", "egen.bootstrap", "worker"], {}, 8781),
        (["python", "-m", "egen.bootstrap", "scheduler"], {}, 8782),
        (["python", "-m", "egen.bootstrap", "api"], {"PORT": "9000"}, 9000),
        (["python", "-m", "egen.bootstrap", "api", "--port", "9100"], {"PORT": "9000"}, 9100),
    ],
)
def test_healthcheck_port(argv, environ, port):
    from egen.bootstrap.healthcheck import port_from_command

    assert port_from_command(argv, environ) == port


@pytest.mark.parametrize("role", [Role.API, Role.WORKER])
def test_healthz_exists_only_when_a_role_is_declared(role, monkeypatch):
    monkeypatch.setenv("EGEN_ROLE", role.value)
    monkeypatch.setenv("ENVIRONMENT", "development")
    app = _sample_app()
    apply_role_to_app(app, role)
    assert "/healthz" in [r.path for r in app.router.routes]
