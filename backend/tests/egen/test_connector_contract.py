# Copyright (c) 2026 CIVITAS. Tous droits réservés.
#
# Ce fichier fait partie d'EGEN Agent Studio. Voir NOTICE pour l'attribution
# à LangConfig (MIT) dont le projet est dérivé.
"""Contrat de connecteur (T6.1) : les schémas sont valides, les exemples les respectent, les abus sont refusés."""

from __future__ import annotations

import copy
import json
import re
from pathlib import Path

import jsonschema
import pytest

ROOT = Path(__file__).resolve().parents[3] / "docs/egen/connecteurs"
SCHEMAS = Path(__file__).resolve().parents[2] / "egen/connectors/schemas"
MANIFEST = json.loads((SCHEMAS / "manifeste-v1.schema.json").read_text(encoding="utf-8"))
RESPONSE = json.loads((SCHEMAS / "reponse-v1.schema.json").read_text(encoding="utf-8"))
EXAMPLES = sorted((ROOT / "exemples").glob("*.json"))


def _valid(instance, schema) -> bool:
    return not list(jsonschema.Draft202012Validator(schema).iter_errors(instance))


def test_schemas_and_examples():
    for schema in (MANIFEST, RESPONSE):
        jsonschema.Draft202012Validator.check_schema(schema)
    assert EXAMPLES
    for path in EXAMPLES:
        manifest = json.loads(path.read_text(encoding="utf-8"))
        assert _valid(manifest, MANIFEST), path.name
        for tool in manifest["tools"]:
            jsonschema.Draft202012Validator.check_schema(tool["input_schema"])
            assert len(f"mcp__{manifest['connector']['id']}__{tool['name']}") <= 64


def test_documented_responses_are_valid():
    document = (ROOT / "contrat-v1.md").read_text(encoding="utf-8")
    examples = [json.loads(line) for line in re.findall(r'^\{"status".*\}$', document, re.M)]
    assert len(examples) == 2 and all(_valid(e, RESPONSE) for e in examples)


@pytest.mark.parametrize(
    "change",
    [
        lambda m: m["connector"].pop("health"),
        lambda m: m["connector"].update(version="1.2"),
        lambda m: m["connector"].update(endpoint="https://u:p@x/mcp"),
        lambda m: m["connector"]["auth"].update(secret_ref="DATABASE_URL"),
        lambda m: m["connector"]["auth"].update(value="secret-en-clair"),
        lambda m: m["tools"][0].update(risk="libre"),
        lambda m: m["tools"][0].pop("idempotent"),
        lambda m: m["tools"][0].update(name="Nom.Avec.Points"),
        lambda m: m["tools"][0].update(input_schema={"type": "string"}),
        lambda m: m.update(tools=[]),
    ],
)
def test_unsafe_manifests_are_refused(change):
    manifest = copy.deepcopy(json.loads(EXAMPLES[0].read_text(encoding="utf-8")))
    change(manifest)
    assert not _valid(manifest, MANIFEST)


def test_ambiguous_responses_are_refused():
    assert not _valid({"status": "ok"}, RESPONSE)
    assert not _valid({"status": "error", "error": {"code": "x", "message": "y", "category": "client"}}, RESPONSE)
