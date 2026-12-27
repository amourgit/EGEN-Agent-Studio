# Copyright (c) 2026 CIVITAS. Tous droits réservés.
#
# Ce fichier fait partie d'EGEN Agent Studio. Voir NOTICE pour l'attribution
# à LangConfig (MIT) dont le projet est dérivé.
"""La spécification ``/v1`` couvre tout ce que la documentation annonce (T5.1)."""

from __future__ import annotations

import json
import re
from pathlib import Path

import yaml

from egen.authorization.policy import V1_SCOPES

DOCS = Path(__file__).resolve().parents[3] / "docs/egen"
SPEC = yaml.safe_load((DOCS / "api/openapi-v1.yaml").read_text(encoding="utf-8"))


def _operations():
    return [(method.upper(), path, op) for path, item in SPEC["paths"].items() for method, op in item.items()]


def test_every_documented_resource_is_specified():
    section = (DOCS / "03-INTERFACES-EXTERNES.md").read_text(encoding="utf-8").split("### 2.2")[1].split("### 2.3")[0]
    specified = {(method, re.sub(r"\{\w+\}", "{}", path)) for method, path, _ in _operations()}
    missing = []
    for line in section.splitlines():
        cell = line.split("|")[1] if line.startswith("| `") else ""
        methods: list[str] = []
        for chunk in re.findall(r"`([^`]+)`", cell):
            head, _, path = chunk.rpartition(" ")
            methods = head.split("/") if head else methods
            target = re.sub(r"\{\w+\}", "{}", path.split("?")[0])
            # « DELETE » d'une collection désigne la suppression d'un élément.
            missing += [(m, path) for m in methods
                        if (m, target) not in specified and not (m == "DELETE" and (m, target + "/{}") in specified)]
    assert missing == []


def test_every_protected_operation_declares_a_known_scope():
    for method, path, operation in _operations():
        if operation.get("security") == []:
            assert path in ("/healthz", "/readyz", "/metrics")
        else:
            assert operation["x-required-scope"] in V1_SCOPES, (method, path)
            assert "401" in operation["responses"] and "403" in operation["responses"]


def test_creations_accept_an_idempotency_key_and_references_resolve():
    for method, path, operation in _operations():
        if method in ("POST", "PUT") and not path.endswith("/cancel"):
            assert {"$ref": "#/components/parameters/IdempotencyKey"} in operation["parameters"], (method, path)
    for reference in re.findall(r'"\$ref": "#/([^"]+)"', json.dumps(SPEC)):
        node = SPEC
        for part in reference.split("/"):
            node = node[part]
