# Copyright (c) 2026 CIVITAS. Tous droits réservés.
#
# Ce fichier fait partie d'EGEN Agent Studio. Voir NOTICE pour l'attribution
# à LangConfig (MIT) dont le projet est dérivé.
"""Preuve de T2.3 : la **même** interface compilée fonctionne avec deux adresses d'API différentes.

``--image <image>`` : teste l'image Docker (lecture seule). Sans ``--image`` : lance ``deploy/docker/web/entrypoint.sh``
avec le nginx de la machine et le dossier ``dist/`` déjà compilé.
"""

from __future__ import annotations

import argparse
import os
import signal
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[2]
WEB_PORT = 8793
NAME = "egen-web-probe"
failures: list[str] = []


def check(label: str, ok: bool, detail: str = "") -> None:
    print(f"{'OK     ' if ok else 'ÉCHEC '} {label} {detail}".rstrip(), flush=True)
    if not ok:
        failures.append(label)
        print(f"::error title=check_web::{label} {detail}"[:900])


def fake_api(name: str, port: int) -> ThreadingHTTPServer:
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args) -> None:
            pass

        def do_GET(self) -> None:
            if self.path.startswith("/api/client"):
                body = f"{self.headers.get('X-Forwarded-For')}|{self.headers.get('X-Forwarded-Proto')}".encode()
                self.send_response(200)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return
            self.send_response(200)
            if self.path.startswith("/api/stream"):
                self.send_header("Content-Type", "text/event-stream")
                self.end_headers()
                self.wfile.write(b"data: premier\n\n")
                self.wfile.flush()
                time.sleep(5)  # le premier événement doit arriver avant la fin
                return
            body = f"{name}|{self.path}|{self.headers.get('Host')}".encode()
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


class Web:
    def __init__(self, image: str | None, env: dict[str, str]) -> None:
        self.image = image
        env = {"PORT": str(WEB_PORT), **env}
        if image:
            subprocess.run(["docker", "rm", "-f", "-v", NAME], capture_output=True)
            command = ["docker", "run", "--name", NAME, "--read-only", "--network", "host"]
            for key, value in env.items():
                command += ["-e", f"{key}={value}"]
            command.append(image)
        else:
            command = ["sh", str(ROOT / "deploy/docker/web/entrypoint.sh")]
            env = {
                "PATH": os.environ["PATH"] + ":/usr/sbin",
                "EGEN_WEB_TEMPLATE": str(ROOT / "deploy/docker/web/nginx.conf.template"),
                "EGEN_WEB_ROOT": str(ROOT / "dist"),
                **env,
            }
        self.process = subprocess.Popen(
            command, env=None if image else env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            text=True, start_new_session=True,
        )

    def ready(self) -> bool:
        deadline = time.time() + 40
        while time.time() < deadline and self.process.poll() is None:
            try:
                return httpx.get(f"http://127.0.0.1:{WEB_PORT}/healthz", timeout=2).status_code == 200
            except httpx.HTTPError:
                time.sleep(0.5)
        return False

    def stop(self) -> str:
        if self.image:
            subprocess.run(["docker", "rm", "-f", "-v", NAME], capture_output=True)
        elif self.process.poll() is None:
            os.killpg(self.process.pid, signal.SIGTERM)
        return self.process.communicate(timeout=30)[0]


def get(path: str) -> httpx.Response:
    return httpx.get(f"http://127.0.0.1:{WEB_PORT}{path}", timeout=10)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--image")
    image = parser.parse_args().image
    apis = [fake_api("api-un", 8794), fake_api("api-deux", 8795)]
    try:
        for name, upstream in (("api-un", "http://127.0.0.1:8794"), ("api-deux", "http://localhost:8795/")):
            web = Web(image, {"EGEN_API_UPSTREAM": upstream})
            try:
                if not web.ready():
                    check(f"{name} : démarrage", False, web.stop()[-600:])
                    continue
                relayed = get("/api/projects?x=jeton-canari").text
                check(f"{name} : /api relayé avec ses paramètres", relayed.startswith(f"{name}|/api/projects?x=jeton-canari|"), relayed)
                check(f"{name} : en-tête Host public conservé", relayed.endswith(f"127.0.0.1:{WEB_PORT}"), relayed)
                check(f"{name} : /v1 relayé", get("/v1/connectors").text.startswith(f"{name}|/v1/connectors|"))
                check(f"{name} : /health/ relayé", get("/health/").text.startswith(f"{name}|/health/"))
                index = get("/workflows/12")
                check(f"{name} : route de l'interface servie", index.status_code == 200 and '<div id="root">' in index.text)
                check(f"{name} : fichier manquant = 404", get("/assets/absent.js").status_code == 404)
                check(f"{name} : en-têtes de sécurité", index.headers.get("x-content-type-options") == "nosniff")
                started = time.time()
                with httpx.stream("GET", f"http://127.0.0.1:{WEB_PORT}/api/stream", timeout=15) as response:
                    first = next(response.iter_lines())
                check(f"{name} : flux d'événements sans tampon", first == "data: premier" and time.time() - started < 3)
            finally:
                log = web.stop()
            check(f"{name} : paramètres absents du journal d'accès", "jeton-canari" not in log)

        spoof = {"X-Forwarded-For": "203.0.113.7", "X-Forwarded-Proto": "https"}
        for label, trusted, expected in (
            ("en-têtes d'un client ignorés", {}, "127.0.0.1|http"),
            ("proxy de confiance pris en compte", {"EGEN_WEB_TRUSTED_PROXY": "127.0.0.1"}, "203.0.113.7|https"),
            ("autre proxy ignoré", {"EGEN_WEB_TRUSTED_PROXY": "192.0.2.9"}, "127.0.0.1|http"),
        ):
            web = Web(image, {"EGEN_API_UPSTREAM": "http://127.0.0.1:8794", **trusted})
            try:
                seen = httpx.get(f"http://127.0.0.1:{WEB_PORT}/api/client", headers=spoof, timeout=10).text if web.ready() else "?"
                check(label, seen == expected, seen)
            finally:
                web.stop()

        for label, env in {
            "adresse absente": {},
            "proxy de confiance mal formé": {"EGEN_API_UPSTREAM": "http://a", "EGEN_WEB_TRUSTED_PROXY": "1.2.3.4;x"},
            "injection de configuration": {"EGEN_API_UPSTREAM": "http://a; return 200"},
            "adresse sur deux lignes": {"EGEN_API_UPSTREAM": "http://a\nhttp://b"},
            "identifiants dans l'adresse": {"EGEN_API_UPSTREAM": "http://u:p@api:8780"},
        }.items():
            web = Web(image, env)
            try:
                code = web.process.wait(timeout=30)
            finally:
                web.stop()
            check(f"refus : {label}", code == 2, f"(code {code})")

        if image:
            uid = subprocess.run(["docker", "run", "--rm", "--entrypoint", "id", image, "-u"], capture_output=True, text=True)
            check("image : utilisateur non-root", uid.stdout.strip() not in ("", "0"))
            grep = subprocess.run(
                ["docker", "run", "--rm", "--entrypoint", "grep", image, "-rl", "localhost:8780", "/usr/share/nginx/html"],
                capture_output=True, text=True,
            )
            check("image : aucune adresse d'API compilée", grep.returncode == 1, grep.stdout[:300])
        else:
            compiled = [p.name for p in (ROOT / "dist").rglob("*.js") if "localhost:8780" in p.read_text(errors="replace")]
            check("compilation : aucune adresse d'API figée", not compiled, str(compiled))
    finally:
        for api in apis:
            api.shutdown()
    print(f"\n{len(failures)} échec(s)." if failures else "\nTous les contrôles de T2.3 réussissent.")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
