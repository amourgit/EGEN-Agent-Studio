# Copyright (c) 2026 CIVITAS. Tous droits réservés.
#
# Ce fichier fait partie d'EGEN Agent Studio. Voir NOTICE pour l'attribution
# à LangConfig (MIT) dont le projet est dérivé.
"""Génération de la documentation des variables d'environnement à partir du registre (tâche T2.6)."""

from __future__ import annotations

from egen.config.variables import HARDENED_ENVIRONMENTS, VARIABLES


def _cell(text: str) -> str:
    return text.replace("|", "\\|")


def render_markdown() -> str:
    lines = [
        "# Variables d'environnement (généré)",
        "",
        "Fichier généré par `scripts/egen/gen_variables_doc.py` à partir de `backend/egen/config/variables.py` ; **ne pas modifier à la main**.",
        "Un contrôle automatique (`backend/tests/egen/test_config.py`) vérifie que ce fichier est à jour et que toute variable lue par le code y figure.",
        "",
        "## Comment la configuration est lue",
        "",
        "1. Les variables de l'environnement du processus ; à défaut, le fichier `.env` à la racine du dépôt.",
        "2. **Mode strict** : dès que `EGEN_ROLE` est défini (lanceur `python -m egen.bootstrap`, conteneurs), toute erreur ci-dessous **empêche le démarrage** avec un message qui dit quoi corriger.",
        "3. **Mode tolérant** : lancement historique `uvicorn main:app` sans `EGEN_ROLE` ; les mêmes problèmes sont signalés en avertissements.",
        "",
        "## Secrets par fichier",
        "",
        "Toute variable marquée « Secret » (hors variables du conteneur PostgreSQL) accepte la forme `<NOM>_FILE` : le chemin absolu d'un fichier contenant la valeur. Voir [secrets.md](secrets.md).",
        "",
        "### Règles du mode strict",
        "",
        "- `ENVIRONMENT` est obligatoire (`development`, `test`, `staging`, `production`).",
        f"- En {' et '.join(HARDENED_ENVIRONMENTS)} : `DEBUG=false`, `ENABLE_EXPERIMENTAL_LOCAL_APIS=false`, `APP_ENCRYPTION_KEY` et `DATABASE_URL` définies, identifiants par défaut de la base refusés.",
        "- Types vérifiés (entier, nombre, booléen, adresse, valeur parmi une liste).",
        "- Une variable `EGEN_*` inconnue, ou une clé inconnue du fichier `.env`, est signalée avec une suggestion (faute de frappe probable).",
        "- `EGEN_STRICT_STARTUP` (vrai par défaut en staging et production) : un échec d'initialisation de la base, des points de sauvegarde, des travailleurs ou du planificateur arrête le démarrage au lieu de continuer en mode dégradé.",
        "",
    ]
    groups: dict[str, list] = {}
    for var in VARIABLES:
        groups.setdefault(var.group, []).append(var)
    for group, items in groups.items():
        lines += [f"## {group}", "", "| Variable | Type | Défaut | Obligatoire en | Secret | Rôle |", "|---|---|---|---|---|---|"]
        for v in items:
            kind = v.kind if not v.choices else f"{v.kind} ({', '.join(v.choices)})"
            default = f"`{_cell(v.default)}`" if v.default else "—"
            required = ", ".join(v.required_in) if v.required_in and len(v.required_in) < 4 else ("tous" if v.required_in else "—")
            lines.append(f"| `{v.name}` | {kind} | {default} | {required} | {'oui' if v.secret else 'non'} | {_cell(v.description)} |")
        lines.append("")
    lines += [f"Total : {len(VARIABLES)} variables.", ""]
    return "\n".join(lines)
