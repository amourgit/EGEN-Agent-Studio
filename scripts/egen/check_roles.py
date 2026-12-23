# Copyright (c) 2026 CIVITAS. Tous droits réservés.
#
# Ce fichier fait partie d'EGEN Agent Studio. Voir NOTICE pour l'attribution
# à LangConfig (MIT) dont le projet est dérivé.
"""Vérification de bout en bout des rôles de processus (tâche T2.5) : lance de vrais processus et observe leurs effets.

Prouve, sur une base PostgreSQL initialisée :
1. ``api`` seul ne traite aucune tâche de la file ; ``worker`` les traite ;
2. ``worker`` et ``scheduler`` n'exposent que la santé (aucune route d'API, pas de documentation) ;
3. seul ``scheduler`` déclenche les planifications (l'API et le travailleur, eux, n'en créent pas) ;
4. ``all`` se comporte comme avant : API complète, tâches traitées, planifications déclenchées.

Prérequis : environnement Python du backend activé, DATABASE_URL défini (base initialisée, voir docs/egen/rapports/baseline.md),
et `scripts/egen/baseline/shim` dans PYTHONPATH si `sentence-transformers` est absent.
Usage : python scripts/egen/check_roles.py
"""

from __future__ import annotations

import os
import signal
import subprocess
import sys
import time
from pathlib import Path

import httpx
from sqlalchemy import create_engine, text

ROOT = Path(__file__).resolve().parents[2]
BACKEND = ROOT / "backend"
PORTS = {"api": 8780, "worker": 8781, "scheduler": 8782, "all": 8783}
PROBE_TYPE = "egen_roles_probe"
failures: list[str] = []
processes: dict[str, subprocess.Popen] = {}


def check(label: str, ok: bool, detail: str = "") -> None:
    print(f"{'OK     ' if ok else 'ÉCHEC '} {label} {detail}".rstrip(), flush=True)
    if not ok:
        failures.append(label)


def start(role: str) -> None:
    env = dict(os.environ, ENVIRONMENT="development", OPENAI_API_KEY=os.environ.get("OPENAI_API_KEY", "fake-key"))
    env.setdefault("APP_ENCRYPTION_KEY", "ZmFrZWtleWZha2VrZXlmYWtla2V5ZmFrZWtleTEyMzQ=")
    log = open(f"/tmp/egen_roles_{role}.log", "w")  # noqa: SIM115 - fermé à l'arrêt du processus
    processes[role] = subprocess.Popen(
        [sys.executable, "-m", "egen.bootstrap", role, "--port", str(PORTS[role])],
        cwd=BACKEND, env=env, stdout=log, stderr=subprocess.STDOUT, preexec_fn=os.setsid,
    )


def stop(role: str) -> None:
    proc = processes.pop(role, None)
    if proc and proc.poll() is None:
        os.killpg(proc.pid, signal.SIGTERM)
        try:
            proc.wait(timeout=45)
        except subprocess.TimeoutExpired:
            os.killpg(proc.pid, signal.SIGKILL)


def wait_ready(role: str, timeout: int = 90) -> bool:
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            if httpx.get(f"http://127.0.0.1:{PORTS[role]}/health/", timeout=2).status_code == 200:
                return True
        except httpx.HTTPError:
            pass
        time.sleep(1)
    return False


def get(role: str, path: str) -> int:
    return httpx.get(f"http://127.0.0.1:{PORTS[role]}{path}", timeout=10).status_code


def log_contains(role: str, needle: str) -> bool:
    return needle in Path(f"/tmp/egen_roles_{role}.log").read_text(errors="replace")


def wait_for(predicate, timeout: int, step: float = 1.0) -> bool:
    deadline = time.time() + timeout
    while time.time() < deadline:
        if predicate():
            return True
        time.sleep(step)
    return False


def main() -> int:
    engine = create_engine(os.environ["DATABASE_URL"])

    def scalar(sql: str, **params):
        with engine.begin() as conn:
            return conn.execute(text(sql), params).scalar()

    def execute(sql: str, **params):
        with engine.begin() as conn:
            conn.execute(text(sql), params)

    def add_probe() -> int:
        return scalar(
            "INSERT INTO background_tasks (task_type, payload, priority, status, retry_count, max_retries, created_at) "
            "VALUES (:t, '{}'::jsonb, 50, 'PENDING', 0, 0, now()) RETURNING id", t=PROBE_TYPE)

    def probe_status(task_id: int) -> str:
        return scalar("SELECT status FROM background_tasks WHERE id = :i", i=task_id)

    def scheduled_runs() -> int:
        return scalar("SELECT count(*) FROM background_tasks WHERE task_type = 'execute_scheduled_workflow'")

    execute("DELETE FROM background_tasks WHERE task_type IN (:p, 'execute_scheduled_workflow')", p=PROBE_TYPE)
    try:
        # ---- 1. api seul : aucune tâche traitée
        print("== Rôle api seul")
        start("api")
        check("api démarre", wait_ready("api"))
        check("api : routes complètes (/api/workflows/ répond 200)", get("api", "/api/workflows/") == 200)
        check("api : documentation disponible (/docs 200)", get("api", "/docs") == 200)
        probe = add_probe()
        time.sleep(12)
        check("api : la tâche de sonde n'est PAS traitée", probe_status(probe) == "PENDING", f"(statut {probe_status(probe)})")
        check("api : journal sans « task queue workers started »", not log_contains("api", "Background task queue workers started"))
        check("api : journal sans « scheduler »", not log_contains("api", "Workflow scheduler service started"))

        # ---- 2. worker : traite, mais santé seulement
        print("== Rôle worker")
        start("worker")
        check("worker démarre", wait_ready("worker"))
        check("worker : /health/ répond 200", get("worker", "/health/") == 200)
        check("worker : /api/workflows/ absent (404)", get("worker", "/api/workflows/") == 404)
        check("worker : /docs absent (404)", get("worker", "/docs") == 404)
        check("worker : la tâche de sonde est traitée", wait_for(lambda: probe_status(probe) != "PENDING", 25), f"(statut {probe_status(probe)})")

        # ---- 3. planification : seul le scheduler déclenche
        print("== Planification")
        wf = httpx.post(f"http://127.0.0.1:{PORTS['api']}/api/workflows/", timeout=20,
                        json={"name": f"roles-{int(time.time())}", "configuration": {"nodes": [], "edges": []}}).json()["id"]
        sched = httpx.post(f"http://127.0.0.1:{PORTS['api']}/api/schedules/", timeout=20,
                           json={"workflow_id": wf, "name": "sonde-roles", "cron_expression": "*/5 * * * *"}).json()["id"]
        execute("UPDATE workflow_schedules SET next_run_at = now() - interval '2 minutes' WHERE id = :i", i=sched)
        time.sleep(36)
        check("api + worker : aucune planification déclenchée en 36 s", scheduled_runs() == 0, f"({scheduled_runs()} tâche(s))")
        start("scheduler")
        check("scheduler démarre", wait_ready("scheduler"))
        check("scheduler : /api/workflows/ absent (404)", get("scheduler", "/api/workflows/") == 404)
        check("scheduler : déclenche la planification", wait_for(lambda: scheduled_runs() >= 1, 50), f"({scheduled_runs()} tâche(s))")
        for role in ("scheduler", "worker", "api"):
            stop(role)
        execute("DELETE FROM workflow_schedules WHERE id = :i", i=sched)
        execute("DELETE FROM background_tasks WHERE task_type IN (:p, 'execute_scheduled_workflow')", p=PROBE_TYPE)

        # ---- 4. all : comme avant
        print("== Rôle all (comportement d'origine)")
        start("all")
        check("all démarre", wait_ready("all"))
        check("all : API complète (/api/workflows/ 200)", get("all", "/api/workflows/") == 200)
        probe = add_probe()
        check("all : traite les tâches", wait_for(lambda: probe_status(probe) != "PENDING", 25), f"(statut {probe_status(probe)})")
        check("all : journal « task queue workers started »", log_contains("all", "Background task queue workers started"))
        check("all : journal « scheduler service started »", log_contains("all", "Workflow scheduler service started"))
    finally:
        for role in list(processes):
            stop(role)
        execute("DELETE FROM background_tasks WHERE task_type IN (:p, 'execute_scheduled_workflow')", p=PROBE_TYPE)
    print("Vérification des rôles réussie" if not failures else f"Vérification des rôles en échec : {failures}")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
