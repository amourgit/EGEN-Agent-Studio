#!/usr/bin/env python3
# Copyright (c) 2026 CIVITAS. Tous droits réservés.
#
# Ce fichier fait partie d'EGEN Agent Studio. Voir NOTICE pour l'attribution
# à LangConfig (MIT) dont le projet est dérivé.
"""Détection des modules inatteignables depuis le point d'entrée (tâche T1.9).

Backend : graphe d'importations Python (analyse syntaxique, importations tardives comprises) à partir de `main`.
Frontend : graphe d'importations TypeScript (chemins relatifs, alias `@/`, `import()` dynamique) à partir de `src/main.tsx`.

Un module « inatteignable » n'est importé, directement ou non, par aucun chemin partant du point d'entrée. Les
modules cités seulement par des tests sont signalés à part. Limite : un chargement par nom construit dynamiquement
(`importlib.import_module(variable)`) n'est pas suivi.

Usage :
    python scripts/egen/find_dead_code.py --backend     # liste les modules Python inatteignables
    python scripts/egen/find_dead_code.py --frontend    # liste les fichiers TypeScript inatteignables
"""

from __future__ import annotations

import argparse
import ast
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BACKEND = ROOT / "backend"
SRC = ROOT / "src"
BACKEND_EXCLUDED = {"tests", "alembic", "scripts", "examples", "__pycache__", "egen", "conftest.py"}
# Modules chargés par convention hors du graphe d'importations (outillage de test, migrations).
BACKEND_ROOTS = {"main"}
# Scripts lancés par chemin de fichier (setup.py, README) : points d'entrée hors de l'application.
SCRIPT_PREFIXES = ("db.init_", "db.seed_", "db.add_")


# ----------------------------- Backend -----------------------------


def module_name(path: Path) -> str:
    rel = path.relative_to(BACKEND).with_suffix("")
    parts = list(rel.parts)
    if parts[-1] == "__init__":
        parts.pop()
    return ".".join(parts)


def backend_modules() -> dict[str, Path]:
    modules = {}
    for path in BACKEND.rglob("*.py"):
        rel = path.relative_to(BACKEND)
        if rel.parts[0] in BACKEND_EXCLUDED or rel.name == "conftest.py":
            continue
        name = module_name(path)
        if name:
            modules[name] = path
    return modules


def imports_of(path: Path, current: str, known: set[str]) -> set[str]:
    try:
        tree = ast.parse(path.read_text(encoding="utf-8", errors="replace"))
    except SyntaxError:
        return set()
    is_package = path.name == "__init__.py"
    package = current if is_package else current.rpartition(".")[0]
    found: set[str] = set()

    def add(name: str) -> None:
        parts = name.split(".")
        for i in range(1, len(parts) + 1):  # importer a.b.c importe aussi a et a.b
            candidate = ".".join(parts[:i])
            if candidate in known:
                found.add(candidate)

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                add(alias.name)
        elif isinstance(node, ast.ImportFrom):
            if node.level:
                base_parts = package.split(".") if package else []
                base_parts = base_parts[: len(base_parts) - (node.level - 1)] if node.level > 1 else base_parts
                base = ".".join(base_parts + ([node.module] if node.module else []))
            else:
                base = node.module or ""
            if base:
                add(base)
            for alias in node.names:
                add(f"{base}.{alias.name}" if base else alias.name)
    return found


def backend_report() -> int:
    modules = backend_modules()
    known = set(modules)
    graph = {name: imports_of(path, name, known) for name, path in modules.items()}
    # Points d'entrée supplémentaires : scripts d'installation et d'outillage (importations et noms de modules cités,
    # par exemple lancés avec `python -m db.init_custom_tools`).
    script_roots: set[str] = set()
    for path in (BACKEND / "scripts").rglob("*.py"):
        script_roots |= imports_of(path, "scripts." + path.stem, known)
        text = path.read_text(encoding="utf-8", errors="replace")
        script_roots |= {name for name in known if "." in name and name in text}
    reached: set[str] = set()
    setup_scripts = sorted(n for n in known if n.startswith(SCRIPT_PREFIXES))
    stack = [m for m in BACKEND_ROOTS if m in graph] + sorted(script_roots) + setup_scripts
    while stack:
        current = stack.pop()
        if current in reached:
            continue
        reached.add(current)
        stack.extend(graph[current] - reached)
    # Importer un module importe ses paquets parents (leurs __init__)
    for name in list(reached):
        parts = name.split(".")
        for i in range(1, len(parts)):
            reached.add(".".join(parts[:i]))

    test_imports: set[str] = set()
    for path in (BACKEND / "tests").rglob("*.py"):
        test_imports |= imports_of(path, "tests." + path.stem, known)

    dead = sorted(n for n in known if n not in reached and not n.endswith("__init__") and n not in setup_scripts)
    only_tests = [n for n in dead if n in test_imports]
    nowhere = [n for n in dead if n not in test_imports]
    loc = lambda n: sum(1 for line in modules[n].read_text(encoding="utf-8", errors="replace").splitlines() if line.strip())  # noqa: E731
    print(f"Modules Python analysés : {len(known)} ; atteignables depuis `main` : {len(reached & known)} ; inatteignables : {len(dead)}\n")
    print(f"## Inatteignables et sans aucun test ({len(nowhere)} modules, {sum(loc(n) for n in nowhere)} lignes)\n")
    for n in nowhere:
        print(f"- `{n}` ({loc(n)} lignes)")
    print(f"\n## Inatteignables mais cités par des tests ({len(only_tests)} modules, {sum(loc(n) for n in only_tests)} lignes)\n")
    for n in only_tests:
        print(f"- `{n}` ({loc(n)} lignes)")
    print(f"\n## Scripts d'installation (points d'entrée hors de l'application, non comptés comme morts) : {len(setup_scripts)}\n")
    for n in setup_scripts:
        print(f"- `{n}`")
    return 0


# ----------------------------- Frontend -----------------------------

TS_IMPORT = re.compile(r"""(?:import|export)\s+(?:[^'"]*?\s+from\s+)?['"]([^'"]+)['"]|import\(\s*['"]([^'"]+)['"]\s*\)""")


def resolve_ts(spec: str, origin: Path) -> Path | None:
    if spec.startswith("@/"):
        base = SRC / spec[2:]
    elif spec.startswith("."):
        base = (origin.parent / spec).resolve()
    else:
        return None
    for candidate in (base, *(base.with_suffix(ext) for ext in (".ts", ".tsx", ".js", ".jsx")), *(base / f"index{ext}" for ext in (".ts", ".tsx"))):
        if candidate.is_file():
            return candidate
    return None


def frontend_report() -> int:
    files = [p for ext in ("*.ts", "*.tsx") for p in SRC.rglob(ext) if "/egen/" not in p.as_posix() and not p.name.endswith(".d.ts")]
    graph: dict[Path, set[Path]] = {}
    for path in files:
        text = path.read_text(encoding="utf-8", errors="replace")
        deps = set()
        for match in TS_IMPORT.finditer(text):
            target = resolve_ts(match.group(1) or match.group(2), path)
            if target:
                deps.add(target)
        graph[path] = deps
    entry = SRC / "main.tsx"
    reached: set[Path] = set()
    stack = [entry]
    while stack:
        current = stack.pop()
        if current in reached or current not in graph:
            continue
        reached.add(current)
        stack.extend(graph[current] - reached)
    dead = sorted(p for p in files if p not in reached)
    loc = lambda p: sum(1 for line in p.read_text(encoding="utf-8", errors="replace").splitlines() if line.strip())  # noqa: E731
    print(f"Fichiers TypeScript analysés : {len(files)} ; atteignables depuis `main.tsx` : {len(reached)} ; inatteignables : {len(dead)} ({sum(loc(p) for p in dead)} lignes)\n")
    for p in dead:
        print(f"- `{p.relative_to(SRC).as_posix()}` ({loc(p)} lignes)")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--backend", action="store_true")
    parser.add_argument("--frontend", action="store_true")
    args = parser.parse_args()
    if not (args.backend or args.frontend):
        parser.error("choisir --backend et/ou --frontend")
    if args.backend:
        backend_report()
    if args.frontend:
        frontend_report()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
