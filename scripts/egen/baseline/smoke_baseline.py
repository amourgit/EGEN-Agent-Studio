# Copyright (c) 2026 CIVITAS. Tous droits réservés.
#
# Ce fichier fait partie d'EGEN Agent Studio. Voir NOTICE pour l'attribution
# à LangConfig (MIT) dont le projet est dérivé.
"""Test de fumée de la base de référence : agent + chat, flux SSE, workflow de bout en bout.

Prérequis : API sur http://127.0.0.1:8765 avec un faux fournisseur (voir run_stack.sh).
Code de sortie : 0 si les parcours attendus fonctionnent, 1 sinon.
Les constats connus de l'amont (voir docs/egen/rapports/baseline.md) sont signalés mais n'échouent pas le test.
"""

import json
import os
import sys
import time
from pathlib import Path

import httpx

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "backend"))
from core.templates.workflow_recipes import get_recipe_by_id, recipe_to_dict  # noqa: E402

BASE = os.getenv("SMOKE_BASE", "http://127.0.0.1:8765")
failures: list[str] = []


def check(label: str, ok: bool, detail: str = "") -> None:
    print(f"{'OK     ' if ok else 'ÉCHEC '} {label} {detail}".rstrip())
    if not ok:
        failures.append(label)


def chat_scenarios(client: httpx.Client) -> None:
    body = {
        "name": f"agent-fumee-{int(time.time())}",
        "description": "test de fumée",
        "category": "test",
        "config": {"model": "gpt-4o-mini", "system_prompt": "Tu es un agent de test.", "use_deepagents": True},
    }
    created = client.post("/api/deepagents/", json=body)
    check("création d'un agent", created.status_code == 200, f"(HTTP {created.status_code})")
    agent_id = created.json()["id"]
    started = client.post("/api/chat/start", json={"agent_id": agent_id})
    check("démarrage d'une session de chat", started.status_code == 200, f"(HTTP {started.status_code})")
    session_id = started.json()["session_id"]

    frames = []
    with client.stream("POST", "/api/chat/message/stream", json={"session_id": session_id, "message": "Dis bonjour."}) as r:
        for line in r.iter_lines():
            if line.startswith("data:"):
                frames.append(json.loads(line[5:]))
    complete = [f for f in frames if f.get("type") == "complete"]
    check("flux SSE : trame finale reçue", bool(complete), f"({len(frames)} trames)")
    check("flux SSE : contenu attendu", bool(complete) and "faux fournisseur" in complete[0].get("content", ""))

    legacy = client.post("/api/chat/message", json={"session_id": session_id, "message": "Encore."})
    if legacy.status_code == 500 and "AsyncPostgresSaver" in legacy.text:
        print("CONSTAT /api/chat/message (non-flux) répond 500 : appel synchrone à AsyncPostgresSaver (constat F4)")
    else:
        check("endpoint non-flux /api/chat/message", legacy.status_code == 200, f"(HTTP {legacy.status_code})")


def workflow_scenario(client: httpx.Client) -> None:
    recipe = recipe_to_dict(get_recipe_by_id("research_content_editor"))
    for node in recipe["nodes"]:
        config = node.get("data", {}).get("config")
        if isinstance(config, dict) and "model" in config:
            config["model"] = "gpt-4o-mini"
            config["fallback_models"] = []
    payload = {"name": f"wf-fumee-{int(time.time())}", "configuration": {"nodes": recipe["nodes"], "edges": recipe["edges"]}}
    created = client.post("/api/workflows/", json=payload)
    check("création d'un workflow", created.status_code == 201, f"(HTTP {created.status_code})")
    workflow_id = created.json()["id"]
    run = client.post(
        "/api/orchestration/execute", json={"workflow_id": workflow_id, "input_data": {"query": "Résume le rôle d'un agent."}}
    )
    check("lancement du workflow", run.status_code == 200, f"(HTTP {run.status_code})")
    task_id = run.json()["task_id"]
    status = {}
    started = time.time()
    while time.time() - started < 120:
        status = client.get(f"/api/orchestration/tasks/{task_id}").json()
        if status["status"] in ("completed", "failed"):
            break
        time.sleep(1)
    check("workflow terminé", status.get("status") == "completed", f"(statut {status.get('status')}, {time.time() - started:.0f} s)")
    result = json.dumps(status.get("result"), ensure_ascii=False)
    check("résultat attendu", "faux fournisseur" in result)


def main() -> int:
    with httpx.Client(headers={"Authorization": f"Bearer {os.environ['SMOKE_TOKEN']}"} if os.getenv("SMOKE_TOKEN") else {}, base_url=BASE, timeout=120) as client:
        check("API joignable", client.get("/").status_code == 200)
        chat_scenarios(client)
        workflow_scenario(client)
    print("Test de fumée réussi" if not failures else f"Test de fumée en échec : {failures}")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
