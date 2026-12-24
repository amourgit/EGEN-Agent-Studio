# Copyright (c) 2026 CIVITAS. Tous droits réservés.
#
# Ce fichier fait partie d'EGEN Agent Studio. Voir NOTICE pour l'attribution
# à LangConfig (MIT) dont le projet est dérivé.
"""Preuve de bout en bout de T2.8 avec de vrais processus : un schéma ancien fait refuser le démarrage de chaque rôle ;
après ``migrate``, tous démarrent.

Prérequis : environnement Python du backend ; ``DATABASE_URL`` = PostgreSQL d'administration **jetable** (le script crée
puis supprime la base ``egen_migrations_probe``).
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
from sqlalchemy.engine import make_url

BACKEND = Path(__file__).resolve().parents[2] / "backend"
NAME = "egen_migrations_probe"
PORT = 8792
failures: list[str] = []


def check(label: str, ok: bool, detail: str = "") -> None:
    print(f"{'OK     ' if ok else 'ÉCHEC '} {label} {detail}".rstrip(), flush=True)
    if not ok:
        failures.append(label)


def run(env: dict[str, str], *args: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, "-m", *args], cwd=BACKEND, env=env, capture_output=True, text=True, timeout=180)


def start(env: dict[str, str], role: str) -> tuple[bool, str]:
    """Retourne (le rôle a servi la santé, journal)."""
    log = Path(f"/tmp/{NAME}_{role}.log")
    with open(log, "w") as handle:
        process = subprocess.Popen(
            [sys.executable, "-m", "egen.bootstrap", role, "--port", str(PORT)],
            cwd=BACKEND, env=env, stdout=handle, stderr=subprocess.STDOUT, start_new_session=True,
        )
    served = False
    deadline = time.time() + 90
    try:
        while time.time() < deadline and process.poll() is None and not served:
            try:
                served = httpx.get(f"http://127.0.0.1:{PORT}/health/", timeout=2).status_code == 200
            except httpx.HTTPError:
                time.sleep(1)
    finally:
        if process.poll() is None:
            os.killpg(process.pid, signal.SIGTERM)
            try:
                process.wait(timeout=45)
            except subprocess.TimeoutExpired:
                os.killpg(process.pid, signal.SIGKILL)
    return served, log.read_text()


def main() -> int:
    base = make_url(os.environ["DATABASE_URL"])
    admin = create_engine(base, isolation_level="AUTOCOMMIT")

    def drop() -> None:
        with admin.connect() as connection:
            connection.execute(text(f"DROP DATABASE IF EXISTS {NAME} WITH (FORCE)"))

    drop()
    with admin.connect() as connection:
        connection.execute(text(f"CREATE DATABASE {NAME}"))
    env = dict(os.environ, ENVIRONMENT="development", EGEN_STRICT_STARTUP="false")
    env["DATABASE_URL"] = base.set(database=NAME).render_as_string(hide_password=False)
    env.setdefault("OPENAI_API_KEY", "fake-key")
    try:
        check("installation neuve par `migrate`", run(env, "egen.bootstrap", "migrate").returncode == 0)
        check("retour à un schéma ancien", run(env, "alembic", "downgrade", "-1").returncode == 0)
        for role in ("all", "api", "worker", "scheduler"):
            served, log = start(env, role)
            check(f"schéma ancien : « {role} » refuse de démarrer", not served and "« outdated »" in log)
        check("mise à jour par `migrate`", run(env, "egen.bootstrap", "migrate").returncode == 0)
        for role in ("all", "api", "worker", "scheduler"):
            served, log = start(env, role)
            check(f"schéma à jour : « {role} » démarre", served, "" if served else log[-1500:])
    finally:
        drop()
    print(f"\n{len(failures)} échec(s)." if failures else "\nTous les contrôles de T2.8 réussissent.")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
