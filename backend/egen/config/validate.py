# Copyright (c) 2026 CIVITAS. Tous droits réservés.
#
# Ce fichier fait partie d'EGEN Agent Studio. Voir NOTICE pour l'attribution
# à LangConfig (MIT) dont le projet est dérivé.
"""Validation de la configuration au démarrage (tâche T2.6).

Deux modes :
* **strict** : activé dès que ``EGEN_ROLE`` est défini (lanceur ``python -m egen.bootstrap``, conteneurs). Toute erreur
  empêche le démarrage avec un message qui dit quoi corriger.
* **tolérant** : lancement historique (`uvicorn main:app` sans ``EGEN_ROLE``). Les problèmes sont signalés en avertissements.
"""

from __future__ import annotations

import difflib
import logging
import os
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path

from egen.config.cors import parse_origins
from egen.egress.policy import parse_rule
from egen.config.variables import BY_NAME, ENVIRONMENTS, HARDENED_ENVIRONMENTS, Variable
from egen.identity.factory import MODES
from egen.identity.oidc import ALLOWED_ALGORITHMS
from egen.secrets import resolve_file_secrets, secret_names

logger = logging.getLogger("egen.config")

TRUE_VALUES = {"true", "1", "yes", "on"}
FALSE_VALUES = {"false", "0", "no", "off"}
DEFAULT_DB_MARKER = "langconfig_dev"  # identifiants publics de l'adresse par défaut
DEFAULT_ENV_FILE = Path(__file__).resolve().parents[3] / ".env"
_UNSET = object()  # « fichier .env par défaut », évalué à l'appel


class ConfigError(RuntimeError):
    """Configuration invalide : le message liste tous les problèmes."""


@dataclass
class Report:
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    environment: str | None = None
    strict: bool = False

    @property
    def ok(self) -> bool:
        return not self.errors

    def format(self) -> str:
        lines = []
        if self.errors:
            lines.append(f"Configuration invalide ({len(self.errors)} erreur(s)) :")
            lines += [f"  - {e}" for e in self.errors]
        if self.warnings:
            lines.append(f"Avertissements de configuration ({len(self.warnings)}) :")
            lines += [f"  - {w}" for w in self.warnings]
        return "\n".join(lines)


def effective_env(dotenv_path: Path | None = DEFAULT_ENV_FILE, environ: Mapping[str, str] | None = None) -> dict[str, str]:
    """Valeurs effectives : fichier `.env` complété et surchargé par l'environnement du processus."""
    values: dict[str, str] = {}
    if dotenv_path and dotenv_path.is_file():
        from dotenv import dotenv_values

        values.update({k: v for k, v in dotenv_values(dotenv_path).items() if v is not None})
    values.update(os.environ if environ is None else environ)
    return values


def dotenv_keys(dotenv_path: Path | None = DEFAULT_ENV_FILE) -> set[str]:
    if not dotenv_path or not dotenv_path.is_file():
        return set()
    from dotenv import dotenv_values

    return set(dotenv_values(dotenv_path))


def is_strict(environ: Mapping[str, str] | None = None) -> bool:
    return "EGEN_ROLE" in (os.environ if environ is None else environ)


def strict_startup_enabled(env: Mapping[str, str]) -> bool:
    """Vrai si un échec d'initialisation d'une fonction indispensable doit empêcher le démarrage."""
    explicit = env.get("EGEN_STRICT_STARTUP")
    if explicit is not None and explicit.strip().lower() in TRUE_VALUES | FALSE_VALUES:
        return explicit.strip().lower() in TRUE_VALUES
    return env.get("ENVIRONMENT", "").strip().lower() in HARDENED_ENVIRONMENTS


def _check_type(var: Variable, raw: str) -> str | None:
    value = raw.strip()
    # La valeur refusée d'un secret n'est jamais recopiée dans un message (donc jamais journalisée).
    shown = "(masqué)" if var.secret else repr(raw)
    if var.kind == "int":
        try:
            int(value)
        except ValueError:
            return f"{var.name}={shown} doit être un entier."
    elif var.kind == "float":
        try:
            float(value)
        except ValueError:
            return f"{var.name}={shown} doit être un nombre."
    elif var.kind == "bool" and value.lower() not in TRUE_VALUES | FALSE_VALUES:
        return f"{var.name}={shown} doit valoir true ou false."
    elif var.kind == "choice" and value.lower() not in var.choices:
        return f"{var.name}={shown} doit être l'une des valeurs : {', '.join(var.choices)}."
    elif var.kind == "url" and value and "://" not in value:
        return f"{var.name}={shown} doit être une adresse complète (avec `://`)."
    return None


def _truthy(env: Mapping[str, str], name: str, default: bool) -> bool:
    raw = env.get(name)
    if raw is None or raw.strip() == "":
        return default
    return raw.strip().lower() in TRUE_VALUES


def _check_access(env: Mapping[str, str], environment: str | None, report: Report, problems: list[str]) -> None:
    """Authentification et CORS (T4.2). Hors développement, les erreurs bloquent **quel que soit le mode de démarrage**."""
    hardened = environment in HARDENED_ENVIRONMENTS
    errors = report.errors if hardened else problems
    mode = env.get("EGEN_AUTH_MODE", "").strip()

    if hardened:
        if mode not in MODES or mode == "none":
            errors.append(f"EGEN_AUTH_MODE doit valoir tokens, oidc ou tokens+oidc en {environment} (actuel : {mode or 'absent'}).")
        elif "oidc" in mode:
            for name in ("EGEN_OIDC_ISSUER", "EGEN_OIDC_AUDIENCE", "EGEN_OIDC_JWKS_URL"):
                if not env.get(name, "").strip():
                    errors.append(f"{name} est obligatoire avec EGEN_AUTH_MODE={mode}.")
            if not env.get("EGEN_OIDC_JWKS_URL", "https://").strip().startswith("https://"):
                errors.append(f"EGEN_OIDC_JWKS_URL doit être en https en {environment}.")
            algorithms = {a.strip() for a in env.get("EGEN_OIDC_ALGORITHMS", "RS256").split(",") if a.strip()}
            if not algorithms or algorithms - set(ALLOWED_ALGORITHMS):
                errors.append(f"EGEN_OIDC_ALGORITHMS : valeurs permises {', '.join(ALLOWED_ALGORITHMS)}.")
    elif environment == "development" and mode in ("", "none"):
        report.warnings.append("AUCUNE AUTHENTIFICATION : quiconque atteint l'API peut tout faire. Poste local uniquement.")

    for entry in filter(str.strip, env.get("EGEN_EGRESS_ALLOW", "").split(",")):
        try:
            parse_rule(entry)
        except ValueError:
            errors.append(f"EGEN_EGRESS_ALLOW : entrée invalide {entry.strip()!r}.")
    refused = parse_origins(env.get("EGEN_CORS_ORIGINS", ""))[1]
    if refused:
        errors.append(f"EGEN_CORS_ORIGINS : origine(s) refusée(s) {', '.join(map(repr, refused))} (forme schéma://hôte[:port], sans « * »).")


def validate(env: Mapping[str, str], strict: bool, file_keys: set[str] | None = None) -> Report:
    """Contrôle une configuration. ``env`` : valeurs effectives ; ``file_keys`` : clés présentes dans le fichier `.env`."""
    report = Report(strict=strict)
    problems = report.errors if strict else report.warnings

    # Types et valeurs permises des variables connues
    for name, raw in env.items():
        var = BY_NAME.get(name)
        if var and raw.strip() != "":
            message = _check_type(var, raw)
            if message:
                problems.append(message)

    # Environnement
    environment = env.get("ENVIRONMENT", "").strip().lower() or None
    report.environment = environment
    if environment is None:
        problems.append(f"ENVIRONMENT n'est pas défini. Le définir explicitement : {', '.join(ENVIRONMENTS)}.")

    # Variables EGEN_* inconnues, et clés du fichier .env inconnues : probablement des fautes de frappe
    candidates = {k for k in env if k.startswith("EGEN_")} | (file_keys or set())
    candidates -= {f"{name}_FILE" for name in secret_names()}
    for name in sorted(candidates):
        if name not in BY_NAME:
            close = difflib.get_close_matches(name, list(BY_NAME), n=1, cutoff=0.8)
            hint = f" Vouliez-vous dire {close[0]} ?" if close else ""
            problems.append(f"Variable inconnue : {name}.{hint}")

    _check_access(env, environment, report, problems)

    # Contrôles des environnements durcis
    if environment in HARDENED_ENVIRONMENTS:
        if _truthy(env, "DEBUG", default=True):
            problems.append(f"DEBUG doit valoir false en {environment} (valeur absente = vrai dans l'original).")
        if _truthy(env, "ENABLE_EXPERIMENTAL_LOCAL_APIS", default=False):
            problems.append(f"ENABLE_EXPERIMENTAL_LOCAL_APIS doit valoir false en {environment}.")
        for var in (v for v in BY_NAME.values() if environment in v.required_in):
            if env.get(var.name, "").strip() == "":
                problems.append(f"{var.name} est obligatoire en {environment}. {var.description}")
        if DEFAULT_DB_MARKER in env.get("DATABASE_URL", ""):
            problems.append(f"DATABASE_URL contient les identifiants par défaut ({DEFAULT_DB_MARKER}) : refusé en {environment}.")
    return report


def check_or_raise(environ: Mapping[str, str] | None = None, dotenv_path: Path | None | object = _UNSET) -> Report:
    """Valide la configuration du processus. Lève ``ConfigError`` en mode strict ; journalise en mode tolérant."""
    path = DEFAULT_ENV_FILE if dotenv_path is _UNSET else dotenv_path
    strict = is_strict(environ)
    env, secret_errors = resolve_file_secrets(effective_env(path, environ))
    if secret_errors:  # bloquant dans les deux modes : jamais de repli sur une valeur par défaut
        raise ConfigError(Report(errors=secret_errors, strict=strict).format())
    report = validate(env, strict, dotenv_keys(path))
    if report.errors:
        raise ConfigError(report.format())
    if report.warnings:
        logger.warning(report.format())
    return report
