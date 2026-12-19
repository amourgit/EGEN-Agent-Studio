#!/usr/bin/env python3
# Copyright (c) 2026 CIVITAS. Tous droits réservés.
#
# Ce fichier fait partie d'EGEN Agent Studio. Voir NOTICE pour l'attribution
# à LangConfig (MIT) dont le projet est dérivé.
"""Inventaire statique du backend : paquets, modèles de base, services, migrations, dépendances entre paquets (T1.1).

Aucune importation de l'application : l'analyse est faite sur l'arbre syntaxique (AST), sans base ni dépendances.

Usage : python scripts/egen/inventory_backend.py > docs/egen/audit/backend-inventaire.md
"""

from __future__ import annotations

import ast
import re
from collections import Counter, defaultdict
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[2] / "backend"
EXCLUDED = {"tests", "__pycache__", "alembic", "examples", "scripts", ".venv", "venv"}


def python_files(root: Path):
    for path in sorted(root.rglob("*.py")):
        if not any(part in EXCLUDED for part in path.relative_to(BACKEND).parts):
            yield path


def loc(path: Path) -> int:
    return sum(1 for line in path.read_text(encoding="utf-8", errors="replace").splitlines() if line.strip())


def first_doc_line(path: Path) -> str:
    try:
        doc = ast.get_docstring(ast.parse(path.read_text(encoding="utf-8", errors="replace"))) or ""
    except SyntaxError:
        return ""
    return doc.strip().splitlines()[0][:110] if doc.strip() else ""


def packages_table() -> str:
    stats: dict[str, list[int]] = defaultdict(lambda: [0, 0])
    for path in python_files(BACKEND):
        rel = path.relative_to(BACKEND)
        key = rel.parts[0] if len(rel.parts) > 1 else "(racine)"
        stats[key][0] += 1
        stats[key][1] += loc(path)
    lines = ["| Paquet | Fichiers | Lignes de code |", "|---|---:|---:|"]
    for key, (files, lines_count) in sorted(stats.items(), key=lambda kv: -kv[1][1]):
        lines.append(f"| `{key}` | {files} | {lines_count} |")
    total_files = sum(v[0] for v in stats.values())
    total_loc = sum(v[1] for v in stats.values())
    lines.append(f"| **Total (hors tests, migrations, scripts, exemples)** | **{total_files}** | **{total_loc}** |")
    return "\n".join(lines)


def models_table() -> str:
    rows = []
    for path in sorted((BACKEND / "models").rglob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8", errors="replace"))
        for node in ast.walk(tree):
            if not isinstance(node, ast.ClassDef):
                continue
            table = None
            columns = 0
            for stmt in node.body:
                if isinstance(stmt, ast.Assign) and any(getattr(t, "id", "") == "__tablename__" for t in stmt.targets):
                    if isinstance(stmt.value, ast.Constant):
                        table = stmt.value.value
                if isinstance(stmt, (ast.Assign, ast.AnnAssign)):
                    value = stmt.value
                    if isinstance(value, ast.Call):
                        func = getattr(value.func, "id", None) or getattr(value.func, "attr", "")
                        if func in {"Column", "mapped_column"}:
                            columns += 1
            if table:
                rows.append((table, node.name, columns, path.name))
    lines = [f"{len(rows)} tables déclarées dans `backend/models/`.", "", "| Table | Classe | Colonnes | Fichier |", "|---|---|---:|---|"]
    lines += [f"| `{t}` | `{c}` | {n} | `{f}` |" for t, c, n, f in sorted(rows)]
    return "\n".join(lines)


def services_table() -> str:
    lines = ["| Service | Lignes | Rôle (première ligne de la documentation du module) |", "|---|---:|---|"]
    for path in sorted((BACKEND / "services").glob("*.py")):
        if path.name == "__init__.py":
            continue
        lines.append(f"| `{path.name}` | {loc(path)} | {first_doc_line(path).replace('|', '/')} |")
    return "\n".join(lines)


def migrations_table() -> str:
    lines = ["| Fichier | Révision | Précède | Objet |", "|---|---|---|---|"]
    for path in sorted((BACKEND / "alembic" / "versions").glob("*.py")):
        text = path.read_text(encoding="utf-8", errors="replace")
        rev = re.search(r"^revision\s*(?::\s*\w+)?\s*=\s*['\"]([^'\"]+)", text, re.M)
        down = re.search(r"^down_revision\s*(?::[^=]+)?=\s*(['\"]([^'\"]*)['\"]|None)", text, re.M)
        lines.append(
            f"| `{path.name}` | `{rev.group(1) if rev else '?'}` | `{(down.group(2) or down.group(1)) if down else '?'}` "
            f"| {first_doc_line(path).replace('|', '/')} |"
        )
    return "\n".join(lines)


def dependency_matrix() -> str:
    tops = sorted({p.name for p in BACKEND.iterdir() if p.is_dir() and p.name not in EXCLUDED and not p.name.startswith(".")})
    edges: Counter[tuple[str, str]] = Counter()
    for path in python_files(BACKEND):
        rel = path.relative_to(BACKEND)
        source = rel.parts[0] if len(rel.parts) > 1 else "(racine)"
        try:
            tree = ast.parse(path.read_text(encoding="utf-8", errors="replace"))
        except SyntaxError:
            continue
        for node in ast.walk(tree):
            modules = []
            if isinstance(node, ast.Import):
                modules = [a.name for a in node.names]
            elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
                modules = [node.module]
            for module in modules:
                target = module.split(".")[0]
                if target in tops and target != source:
                    edges[(source, target)] += 1
    sources = sorted({s for s, _ in edges})
    lines = ["Nombre d'importations de chaque paquet (ligne) vers un autre paquet (colonne).", ""]
    lines.append("| de \\ vers | " + " | ".join(f"`{t}`" for t in tops) + " |")
    lines.append("|---|" + "---:|" * len(tops))
    for source in sources:
        lines.append(f"| `{source}` | " + " | ".join(str(edges.get((source, t), "") or "") for t in tops) + " |")
    return "\n".join(lines)


def main() -> None:
    print("# Inventaire du backend (généré)\n")
    print("Fichier généré par `scripts/egen/inventory_backend.py` ; ne pas modifier à la main.\n")
    print("## Paquets\n\n" + packages_table() + "\n")
    print("## Modèles de base de données\n\n" + models_table() + "\n")
    print("## Services\n\n" + services_table() + "\n")
    print("## Migrations\n\n" + migrations_table() + "\n")
    print("## Dépendances entre paquets\n\n" + dependency_matrix() + "\n")


if __name__ == "__main__":
    main()
