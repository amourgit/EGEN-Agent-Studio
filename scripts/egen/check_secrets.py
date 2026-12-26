# Copyright (c) 2026 CIVITAS. Tous droits réservés.
#
# Ce fichier fait partie d'EGEN Agent Studio. Voir NOTICE pour l'attribution
# à LangConfig (MIT) dont le projet est dérivé.
"""Preuve de bout en bout de T2.7 : la plateforme démarre avec des secrets **uniquement par fichiers**, sans fuite.

Des secrets-témoins sont cherchés dans les journaux, dans l'environnement initial des processus et, avec ``--docker``,
dans ``docker inspect`` et ``docker logs`` d'un vrai conteneur.

Prérequis : environnement Python du backend ; ``DATABASE_URL`` = PostgreSQL d'administration **jetable** (rôle autorisé à
créer un rôle et une base). ``--docker`` : démon Docker ; l'interpréteur et le dépôt de l'hôte sont montés en lecture
seule dans une image vide, en attendant l'image officielle (T2.2).
"""

from __future__ import annotations

import argparse
import io
import json
import os
import secrets
import shutil
import signal
import subprocess
import sys
import tarfile
import tempfile
import time
from pathlib import Path

import httpx
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

ROOT = Path(__file__).resolve().parents[2]
BACKEND = ROOT / "backend"
PORT = 8791
NAME = "egen_secrets_probe"
IMAGE = "egen-secrets-probe"
CANARIES = {key: f"canari{key}{secrets.token_hex(12)}" for key in ("db", "cle", "openai")}
failures: list[str] = []


def check(label: str, ok: bool, detail: str = "") -> None:
    print(f"{'OK     ' if ok else 'ÉCHEC '} {label} {detail}".rstrip(), flush=True)
    if not ok:
        failures.append(label)


def leaked(content: str) -> list[str]:
    return [name for name, value in CANARIES.items() if value in content]


def healthy(alive) -> bool:
    deadline = time.time() + 90
    while time.time() < deadline and alive():
        try:
            if httpx.get(f"http://127.0.0.1:{PORT}/health/", timeout=2).status_code == 200:
                return True
        except httpx.HTTPError:
            time.sleep(1)
    return False


def base_env(directory: Path) -> dict[str, str]:
    """Environnement **propre** : aucun secret hérité du poste."""
    keep = {k: os.environ[k] for k in ("PATH", "HOME", "LANG", "PYTHONPATH") if k in os.environ}
    return keep | {
        "ENVIRONMENT": "production",
        "DEBUG": "false",
        "EGEN_AUTH_MODE": "tokens",
        "DATABASE_URL_FILE": str(directory / "database_url"),
        "APP_ENCRYPTION_KEY_FILE": str(directory / "app_encryption_key"),
        "OPENAI_API_KEY_FILE": str(directory / "openai_api_key"),
    }


def run_role(env: dict[str, str], log: Path) -> subprocess.Popen:
    with open(log, "w") as handle:
        return subprocess.Popen(
            [sys.executable, "-m", "egen.bootstrap", "api", "--port", str(PORT)],
            cwd=BACKEND, env=env, stdout=handle, stderr=subprocess.STDOUT, start_new_session=True,
        )


def stop(process: subprocess.Popen) -> None:
    if process.poll() is None:
        os.killpg(process.pid, signal.SIGTERM)
        try:
            process.wait(timeout=45)
        except subprocess.TimeoutExpired:
            os.killpg(process.pid, signal.SIGKILL)


def check_processes(directory: Path) -> None:
    env = base_env(directory)
    log = directory.parent / "api.log"
    process = run_role(env, log)
    try:
        ok = healthy(lambda: process.poll() is None)
        check("processus : démarrage en production avec secrets uniquement par fichiers", ok)
        if not ok:
            print(log.read_text()[-3000:])
            return
        initial = Path(f"/proc/{process.pid}/environ").read_bytes().decode(errors="replace")
        check("processus : aucun secret dans l'environnement initial", not leaked(initial), str(leaked(initial)))
    finally:
        stop(process)
    check("processus : aucun secret dans les journaux", not leaked(log.read_text()), str(leaked(log.read_text())))

    # Cas d'échec : les messages ne doivent rien révéler.
    cases = {
        "secret en clair et par fichier": {"OPENAI_API_KEY": CANARIES["openai"]},
        "fichier absent": {"APP_ENCRYPTION_KEY_FILE": str(directory / "absent")},
    }
    for label, extra in cases.items():
        process = run_role(env | extra, log)
        try:
            code = process.wait(timeout=60)
        finally:
            stop(process)
        check(f"refus : {label}", code == 2 and not leaked(log.read_text()), f"(code {code})")

    wrong = directory / "database_url_fausse"
    wrong.write_text((directory / "database_url").read_text().replace(CANARIES["db"], CANARIES["db"] + "faux"))
    process = run_role(env | {"DATABASE_URL_FILE": str(wrong)}, log)
    try:
        served = healthy(lambda: process.poll() is None)
    finally:
        stop(process)
    check("refus : mauvais mot de passe, sans le journaliser", not served and not leaked(log.read_text()), str(leaked(log.read_text())))


def build_empty_image() -> None:
    """Image sans contenu : seuls les liens et dossiers nécessaires pour monter le ``/usr`` de l'hôte."""
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w") as archive:
        for name, mode in (("usr", 0o755), ("proc", 0o755), ("tmp", 0o1777), ("etc", 0o755)):
            info = tarfile.TarInfo(name)
            info.type, info.mode = tarfile.DIRTYPE, mode
            archive.addfile(info)
        for name in ("bin", "sbin", "lib", "lib64"):
            info = tarfile.TarInfo(name)
            info.type, info.linkname = tarfile.SYMTYPE, f"usr/{name}"
            archive.addfile(info)
    subprocess.run(["docker", "import", "-", IMAGE], input=buffer.getvalue(), check=True, capture_output=True)


def check_docker(directory: Path, image: str | None) -> None:
    if image is None:
        build_empty_image()
    env = base_env(directory)
    env.pop("HOME", None)
    env["PATH"] = "/usr/bin:/bin"
    env["HOME"] = "/tmp"
    # Image officielle : seuls les secrets sont montés. Sinon, l'interpréteur et le dépôt de l'hôte.
    mounts = {str(directory)} if image else {"/usr", str(Path(sys.prefix).resolve()), str(ROOT), str(directory)}
    if image:
        env = {k: v for k, v in env.items() if k not in ("PATH", "HOME", "PYTHONPATH")}
    command = ["docker", "run", "-d", "--name", NAME, "--network", "host"]
    for path in sorted(mounts):
        command += ["-v", f"{path}:{path}:ro"]
    for key, value in env.items():
        command += ["-e", f"{key}={value}"]
    if image:
        command += [image, "api", "--port", str(PORT)]
    else:
        command += ["-w", str(BACKEND), IMAGE, f"{sys.prefix}/bin/python", "-m", "egen.bootstrap", "api", "--port", str(PORT)]
    subprocess.run(["docker", "rm", "-f", NAME], capture_output=True)
    try:
        subprocess.run(command, check=True, capture_output=True, text=True)

        def alive() -> bool:
            out = subprocess.run(["docker", "inspect", "-f", "{{.State.Running}}", NAME], capture_output=True, text=True)
            return out.stdout.strip() == "true"

        ok = healthy(alive)
        inspect = subprocess.run(["docker", "inspect", NAME], capture_output=True, text=True, check=True).stdout
        logs = subprocess.run(["docker", "logs", NAME], capture_output=True, text=True, check=True)
        output = logs.stdout + logs.stderr
        check("docker : démarrage avec secrets uniquement par fichiers", ok)
        if not ok:
            print(output[-3000:])
        configured = json.loads(inspect)[0]["Config"]["Env"]
        check("docker : `inspect` montre les chemins", any(v.startswith("DATABASE_URL_FILE=") for v in configured))
        check("docker : aucun secret dans `inspect`", not leaked(inspect), str(leaked(inspect)))
        check("docker : aucun secret dans `logs`", bool(output) and not leaked(output), str(leaked(output)))
    finally:
        subprocess.run(["docker", "rm", "-f", NAME], capture_output=True)
        if image is None:
            subprocess.run(["docker", "rmi", IMAGE], capture_output=True)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--docker", action="store_true")
    parser.add_argument("--image", help="image officielle du backend (implique --docker, sans les essais sur l'hôte)")
    args = parser.parse_args()
    admin_url = make_url(os.environ["DATABASE_URL"])
    admin = create_engine(admin_url, isolation_level="AUTOCOMMIT")

    def drop() -> None:
        with admin.connect() as connection:
            connection.execute(text(f"DROP DATABASE IF EXISTS {NAME} WITH (FORCE)"))
            connection.execute(text(f"DROP ROLE IF EXISTS {NAME}"))

    work = Path(tempfile.mkdtemp(prefix="egen-secrets-"))
    directory = work / "secrets"
    try:
        drop()
        with admin.connect() as connection:
            connection.execute(text(f"CREATE ROLE {NAME} LOGIN SUPERUSER PASSWORD '{CANARIES['db']}'"))
            connection.execute(text(f"CREATE DATABASE {NAME} OWNER {NAME}"))
        directory.mkdir(mode=0o700)
        url = admin_url.set(username=NAME, password=CANARIES["db"], database=NAME)
        (directory / "database_url").write_text(url.render_as_string(hide_password=False) + "\n")
        (directory / "app_encryption_key").write_text(CANARIES["cle"] + "\n")
        (directory / "openai_api_key").write_text(CANARIES["openai"] + "\n")
        if args.image:
            directory.chmod(0o755)  # lisible par l'utilisateur 10001 ; le dossier parent reste privé
            for secret in directory.iterdir():
                secret.chmod(0o444)
            migration = ["docker", "run", "--rm", "--network", "host", "-v", f"{directory}:{directory}:ro"]
            for key, value in base_env(directory).items():
                if key not in ("PATH", "HOME", "PYTHONPATH"):
                    migration += ["-e", f"{key}={value}"]
            migration += [args.image, "migrate"]
        else:
            migration = [sys.executable, "-m", "egen.bootstrap", "migrate"]
        schema = subprocess.run(
            migration, cwd=BACKEND, env=None if args.image else base_env(directory),
            capture_output=True, text=True, timeout=300,
        )
        output = schema.stdout + schema.stderr
        check("`migrate` en production avec secrets par fichiers, sans les journaliser", schema.returncode == 0 and not leaked(output), output[-500:] if schema.returncode else "")
        if args.image:
            check_docker(directory, args.image)
        else:
            check_processes(directory)
            if args.docker:
                check_docker(directory, None)
    finally:
        drop()
        shutil.rmtree(work, ignore_errors=True)
    print(f"\n{len(failures)} échec(s)." if failures else "\nTous les contrôles de T2.7 réussissent.")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
