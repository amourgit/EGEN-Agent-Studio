# Copyright (c) 2026 CIVITAS. Tous droits réservés.
#
# Ce fichier fait partie d'EGEN Agent Studio. Voir NOTICE pour l'attribution
# à LangConfig (MIT) dont le projet est dérivé.
"""Tests de la configuration validée (tâche T2.6)."""

import ast
import re
import sys
from pathlib import Path

import pytest

from egen.bootstrap import Role
from egen.bootstrap.__main__ import main as launcher_main
from egen.bootstrap.lifespan import STEPS, Step, build_lifespan
from egen.config import BY_NAME, VARIABLES, ConfigError, check_or_raise, strict_startup_enabled, validate
from egen.secrets import secret_names
from egen.config.docs import render_markdown
from egen.config.variables import OS_VARIABLES

BACKEND = Path(__file__).resolve().parents[2]
ROOT = BACKEND.parent
GOOD_PROD = {
    "ENVIRONMENT": "production", "DEBUG": "false", "EGEN_AUTH_MODE": "tokens", "APP_ENCRYPTION_KEY": "k" * 44,
    "DATABASE_URL": "postgresql://egen:secret@db:5432/egen",
}


# ---------------------------------------------------------------- registre et documentation


def test_registry_is_consistent():
    assert len(BY_NAME) == len(VARIABLES)
    for var in VARIABLES:
        assert var.kind in {"str", "int", "float", "bool", "url", "choice"}
        assert var.description.strip()
        assert (var.kind == "choice") == bool(var.choices)


ENV_READ = re.compile(r"""(?:os\.getenv|os\.environ\.get|environ\.get|getenv)\(\s*['"]([A-Z][A-Z0-9_]+)['"]|os\.environ\[\s*['"]([A-Z][A-Z0-9_]+)['"]\s*\]""")
EXCLUDED_DIRS = ("tests", "alembic", "examples", "scripts", "egen", "__pycache__", "core/codegen")  # codegen : modèles de code exporté


def test_every_environment_variable_read_by_the_code_is_documented():
    missing = {}
    for path in BACKEND.rglob("*.py"):
        rel = path.relative_to(BACKEND).as_posix()
        if rel.startswith(EXCLUDED_DIRS) or rel == "conftest.py":
            continue
        for match in ENV_READ.finditer(path.read_text(encoding="utf-8", errors="replace")):
            name = match.group(1) or match.group(2)
            if name not in BY_NAME and name not in OS_VARIABLES:
                missing.setdefault(name, rel)
    assert not missing, f"Variables lues mais absentes du registre egen/config/variables.py : {missing}"


def test_every_settings_field_is_documented():
    tree = ast.parse((BACKEND / "config.py").read_text(encoding="utf-8"))
    settings = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == "Settings")
    fields = {s.target.id.upper() for s in settings.body if isinstance(s, ast.AnnAssign) and isinstance(s.target, ast.Name) and not s.target.id.startswith("_")}
    assert not (fields - set(BY_NAME)), f"Champs de Settings absents du registre : {sorted(fields - set(BY_NAME))}"


def test_every_variable_of_env_example_is_documented():
    names = set(re.findall(r"^#?\s*([A-Z][A-Z0-9_]+)=", (ROOT / ".env.example").read_text(encoding="utf-8"), re.M))
    names -= {f"{name}_FILE" for name in secret_names()}  # forme fichier des secrets (T2.7)
    assert not (names - set(BY_NAME)), f"Variables de .env.example absentes du registre : {sorted(names - set(BY_NAME))}"


def test_generated_documentation_is_up_to_date():
    target = ROOT / "docs" / "egen" / "operations" / "variables.md"
    assert target.read_text(encoding="utf-8") == render_markdown(), "Relancer scripts/egen/gen_variables_doc.py"


# ---------------------------------------------------------------- validation


def test_strict_requires_environment():
    report = validate({}, strict=True)
    assert any("ENVIRONMENT n'est pas défini" in e for e in report.errors)


def test_tolerant_mode_only_warns():
    report = validate({}, strict=False)
    assert report.ok and any("ENVIRONMENT" in w for w in report.warnings)


@pytest.mark.parametrize("name, value, fragment", [
    ("DB_POOL_SIZE", "abc", "entier"), ("DEFAULT_TEMPERATURE", "chaud", "nombre"), ("DEBUG", "peut-être", "true ou false"),
    ("ENVIRONMENT", "prod", "l'une des valeurs"), ("DATABASE_URL", "localhost/db", "adresse complète"),
])
def test_invalid_values_are_reported(name, value, fragment):
    report = validate({"ENVIRONMENT": "development", name: value}, strict=True)
    assert any(name in e and fragment in e for e in report.errors), report.errors


def test_good_production_configuration_passes():
    assert validate(GOOD_PROD, strict=True).ok


@pytest.mark.parametrize("env", ["production", "staging"])
def test_hardened_environments_refuse_unsafe_defaults(env):
    report = validate({"ENVIRONMENT": env}, strict=True)
    text = " ".join(report.errors)
    assert "DEBUG doit valoir false" in text and "APP_ENCRYPTION_KEY est obligatoire" in text and "DATABASE_URL est obligatoire" in text


def test_production_refuses_default_database_credentials_and_experimental_apis():
    env = dict(GOOD_PROD, DATABASE_URL="postgresql://langconfig:langconfig_dev@localhost:5433/langconfig", ENABLE_EXPERIMENTAL_LOCAL_APIS="true")
    text = " ".join(validate(env, strict=True).errors)
    assert "identifiants par défaut" in text and "ENABLE_EXPERIMENTAL_LOCAL_APIS doit valoir false" in text


def test_development_does_not_require_production_settings():
    assert validate({"ENVIRONMENT": "development"}, strict=True).ok


def test_unknown_egen_variable_gets_a_suggestion():
    report = validate({"ENVIRONMENT": "development", "EGEN_ROLES": "api"}, strict=True)
    assert any("EGEN_ROLES" in e and "EGEN_ROLE" in e for e in report.errors)


def test_unknown_key_in_dotenv_file_is_reported():
    report = validate({"ENVIRONMENT": "development"}, strict=True, file_keys={"DATABSE_URL", "DEBUG"})
    assert any("DATABSE_URL" in e and "DATABASE_URL" in e for e in report.errors)


def test_check_or_raise_lists_all_problems_in_strict_mode():
    with pytest.raises(ConfigError) as error:
        check_or_raise({"EGEN_ROLE": "api", "DB_POOL_SIZE": "x"}, dotenv_path=None)
    message = str(error.value)
    assert "ENVIRONMENT" in message and "DB_POOL_SIZE" in message


def test_check_or_raise_without_egen_role_is_tolerant():
    assert check_or_raise({}, dotenv_path=None).warnings


def test_environment_variables_override_the_dotenv_file(tmp_path):
    from egen.config import effective_env

    dotenv = tmp_path / ".env"
    dotenv.write_text("ENVIRONMENT=production\nDEBUG=true\n", encoding="utf-8")
    values = effective_env(dotenv, {"DEBUG": "false"})
    assert values["ENVIRONMENT"] == "production" and values["DEBUG"] == "false"


@pytest.mark.parametrize("env, expected", [
    ({"ENVIRONMENT": "production"}, True), ({"ENVIRONMENT": "staging"}, True), ({"ENVIRONMENT": "development"}, False), ({}, False),
    ({"ENVIRONMENT": "production", "EGEN_STRICT_STARTUP": "false"}, False), ({"ENVIRONMENT": "development", "EGEN_STRICT_STARTUP": "true"}, True),
])
def test_strict_startup_default(env, expected):
    assert strict_startup_enabled(env) is expected


def test_launcher_refuses_to_start_with_invalid_configuration(monkeypatch, capsys):
    for name in list(BY_NAME):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("EGEN_ROLE", "worker")  # le lanceur écrit EGEN_ROLE : monkeypatch le restaure à la fin du test
    monkeypatch.setenv("ENVIRONMENT", "production")
    monkeypatch.setattr(sys.modules["egen.config.validate"], "DEFAULT_ENV_FILE", Path("/inexistant/.env"))
    assert launcher_main(["worker"]) == 2
    err = capsys.readouterr().err
    assert "Configuration invalide" in err and "APP_ENCRYPTION_KEY" in err and "variables.md" in err


# ---------------------------------------------------------------- démarrage strict


def _steps(journal, failing):
    def make(name):
        async def start():
            if name == failing:
                raise RuntimeError("panne simulée")
            journal.append(name)

        return start

    return [Step(s.name, s.feature, make(s.name) if s.start else None, None, s.optional_import) for s in STEPS]


@pytest.mark.asyncio
async def test_strict_startup_refuses_to_start_when_a_critical_step_fails():
    journal = []
    with pytest.raises(RuntimeError, match="panne simulée"):
        async with build_lifespan(Role.WORKER, _steps(journal, "checkpointer"), strict=True)(None):
            pass
    assert "task_workers" not in journal


@pytest.mark.asyncio
async def test_strict_startup_tolerates_a_non_critical_failure():
    journal = []
    async with build_lifespan(Role.WORKER, _steps(journal, "mcp"), strict=True)(None):
        pass
    assert "task_workers" in journal


@pytest.mark.asyncio
async def test_tolerant_startup_continues_after_a_critical_failure():
    journal = []
    async with build_lifespan(Role.WORKER, _steps(journal, "checkpointer"), strict=False)(None):
        pass
    assert "task_workers" in journal
