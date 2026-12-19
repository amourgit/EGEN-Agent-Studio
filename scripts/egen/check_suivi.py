#!/usr/bin/env python3
# Copyright (c) 2026 CIVITAS. Tous droits réservés.
#
# Ce fichier fait partie d'EGEN Agent Studio. Voir NOTICE pour l'attribution
# à LangConfig (MIT) dont le projet est dérivé.
"""Contrôle de cohérence entre le plan de travail et le fichier de suivi (tâche T0.4).

Règles vérifiées :
1. Les identifiants de tâches du plan et du suivi sont exactement les mêmes, avec les mêmes titres.
2. Chaque dépendance (« Dépend de ») désigne une tâche existante, jamais une phase ultérieure, jamais la tâche elle-même.
3. Une tâche cochée [x] n'a que des dépendances cochées [x].
4. Chaque tâche cochée [x] a une ligne dans le journal d'avancement.
5. La « Prochaine tâche » du suivi est la première tâche du plan, dans l'ordre, qui est à faire ([ ]) ou en cours ([~])
   et dont toutes les dépendances sont terminées.
6. Les liens relatifs entre documents Markdown de docs/egen/ pointent vers des fichiers existants.

États : [ ] à faire, [~] en cours, [x] terminée, [!] bloquée, [-] différée sur décision du responsable.

Usage :
    python scripts/egen/check_suivi.py              # contrôle docs/egen/
    python scripts/egen/check_suivi.py --self-test  # auto-test sur des fichiers temporaires
"""

from __future__ import annotations

import argparse
import contextlib
import io
import re
import sys
import tempfile
from pathlib import Path

TASK_ID = r"T\d+\.\d+"
PLAN_TASK = re.compile(rf"^### ({TASK_ID}) — (.+?)\s*$", re.M)
SUIVI_TASK = re.compile(rf"^- \[([ x~!\-])\] \*\*({TASK_ID})\*\* — (.+?)\s*$", re.M)
DEPENDS = re.compile(r"\*\*Dépend de\*\* : ([^\n]+)")
NEXT_TASK = re.compile(rf"## Prochaine tâche\s+\*\*({TASK_ID})\b")
MD_LINK = re.compile(r"\]\(([^)#\s]+\.md)(?:#[^)]*)?\)")


def phase_of(task_id: str) -> int:
    return int(task_id[1:].split(".")[0])


def clean_title(title: str) -> str:
    return title.replace(" *(fait)*", "").strip()


def parse_plan(text: str) -> tuple[list[str], dict[str, str], dict[str, list[str]]]:
    order: list[str] = []
    titles: dict[str, str] = {}
    deps: dict[str, list[str]] = {}
    matches = list(PLAN_TASK.finditer(text))
    for index, match in enumerate(matches):
        task_id = match.group(1)
        end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
        block = text[match.end() : end]
        order.append(task_id)
        titles[task_id] = clean_title(match.group(2))
        found = DEPENDS.search(block)
        deps[task_id] = re.findall(TASK_ID, found.group(1)) if found else []
    return order, titles, deps


def parse_suivi(text: str) -> tuple[dict[str, str], dict[str, str]]:
    states: dict[str, str] = {}
    titles: dict[str, str] = {}
    for match in SUIVI_TASK.finditer(text):
        states[match.group(2)] = match.group(1)
        titles[match.group(2)] = clean_title(match.group(3))
    return states, titles


def check(docs_dir: Path) -> list[str]:
    errors: list[str] = []
    plan_path = docs_dir / "07-PLAN-DE-TRAVAIL.md"
    suivi_path = docs_dir / "08-SUIVI.md"
    for path in (plan_path, suivi_path):
        if not path.is_file():
            return [f"Fichier absent : {path}"]
    plan_text = plan_path.read_text(encoding="utf-8")
    suivi_text = suivi_path.read_text(encoding="utf-8")

    order, plan_titles, deps = parse_plan(plan_text)
    states, suivi_titles = parse_suivi(suivi_text)

    # 1. Mêmes identifiants et mêmes titres
    for task_id in order:
        if task_id not in states:
            errors.append(f"{task_id} est dans le plan mais pas dans le suivi.")
        elif plan_titles[task_id] != suivi_titles[task_id]:
            errors.append(f"{task_id} : titre différent entre le plan et le suivi.")
    for task_id in states:
        if task_id not in plan_titles:
            errors.append(f"{task_id} est dans le suivi mais pas dans le plan.")

    # 2. Dépendances valides
    for task_id in order:
        for dep in deps[task_id]:
            if dep == task_id:
                errors.append(f"{task_id} dépend de lui-même.")
            elif dep not in plan_titles:
                errors.append(f"{task_id} dépend de {dep}, qui n'existe pas dans le plan.")
            elif phase_of(dep) > phase_of(task_id):
                errors.append(f"{task_id} dépend de {dep}, qui appartient à une phase ultérieure.")

    # 3. Une tâche terminée n'a que des dépendances terminées
    for task_id in order:
        if states.get(task_id) == "x":
            for dep in deps[task_id]:
                if states.get(dep) != "x":
                    errors.append(f"{task_id} est terminée alors que sa dépendance {dep} ne l'est pas.")

    # 4. Journal d'avancement pour chaque tâche terminée
    journal = suivi_text.split("## Journal d'avancement", 1)[-1]
    for task_id in order:
        if states.get(task_id) == "x" and not re.search(rf"^\|[^|]*\|\s*{re.escape(task_id)}\s*\|", journal, re.M):
            errors.append(f"{task_id} est terminée mais absente du journal d'avancement.")

    # 5. Prochaine tâche
    expected = next(
        (t for t in order if states.get(t) in (" ", "~") and all(states.get(d) == "x" for d in deps[t])),
        None,
    )
    declared = NEXT_TASK.search(suivi_text)
    if declared is None:
        errors.append("La section « Prochaine tâche » est absente ou mal formée.")
    elif declared.group(1) != expected:
        errors.append(f"Prochaine tâche déclarée : {declared.group(1)} ; attendue d'après le plan : {expected}.")

    # 6. Liens relatifs entre documents
    for md in sorted(docs_dir.rglob("*.md")):
        for link in MD_LINK.findall(md.read_text(encoding="utf-8")):
            if "://" in link:
                continue
            if not (md.parent / link).resolve().is_file():
                errors.append(f"Lien cassé dans {md.relative_to(docs_dir)} : {link}")

    return errors


def run(docs_dir: Path) -> int:
    errors = check(docs_dir)
    for message in errors:
        print(f"ERREUR : {message}")
    if not errors:
        order, _, _ = parse_plan((docs_dir / "07-PLAN-DE-TRAVAIL.md").read_text(encoding="utf-8"))
        print(f"Plan et suivi cohérents ({len(order)} tâches).")
    return 1 if errors else 0


# --------------------------------------------------------------------------------------
# Auto-test
# --------------------------------------------------------------------------------------

PLAN = """# Plan
### T0.1 — Premier
- **Dépend de** : —
### T0.2 — Second
- **Dépend de** : T0.1
### T1.1 — Troisième
- **Dépend de** : T0.2
"""


def suivi(states: tuple[str, str, str], next_task: str, journal: str) -> str:
    lines = "\n".join(
        f"- [{s}] **{t}** — {title}"
        for s, t, title in zip(states, ("T0.1", "T0.2", "T1.1"), ("Premier", "Second", "Troisième"), strict=True)
    )
    return f"## Prochaine tâche\n\n**{next_task}**\n\n{lines}\n\n## Journal d'avancement\n\n| Date | Tâche | R |\n|---|---|---|\n{journal}"


def self_test() -> int:
    failures: list[str] = []

    def expect(name: str, plan: str, suivi_text: str, ok: bool) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            docs = Path(tmp)
            (docs / "07-PLAN-DE-TRAVAIL.md").write_text(plan, encoding="utf-8")
            (docs / "08-SUIVI.md").write_text(suivi_text, encoding="utf-8")
            with contextlib.redirect_stdout(io.StringIO()):
                result = check(docs) == []
        if result != ok:
            failures.append(f"{name} : résultat {result}, attendu {ok}")

    j1 = "| 2026 | T0.1 | ok |\n"
    expect("cohérent, rien de fait", PLAN, suivi((" ", " ", " "), "T0.1", ""), True)
    expect("cohérent, T0.1 faite", PLAN, suivi(("x", " ", " "), "T0.2", j1), True)
    expect("mauvaise prochaine tâche", PLAN, suivi(("x", " ", " "), "T1.1", j1), False)
    expect("terminée sans journal", PLAN, suivi(("x", " ", " "), "T0.2", ""), False)
    expect("terminée avec dépendance non terminée", PLAN, suivi((" ", "x", " "), "T0.1", "| 2026 | T0.2 | ok |\n"), False)
    expect("tâche du plan absente du suivi", PLAN + "### T1.2 — Quatrième\n- **Dépend de** : T1.1\n",
           suivi((" ", " ", " "), "T0.1", ""), False)
    expect("dépendance vers phase ultérieure", PLAN.replace("Premier\n- **Dépend de** : —", "Premier\n- **Dépend de** : T1.1", 1),
           suivi((" ", " ", " "), "T0.1", ""), False)
    expect("tâche différée ne débloque pas la suivante", PLAN, suivi(("-", " ", " "), "T0.2", ""), False)

    for message in failures:
        print(f"ÉCHEC auto-test : {message}")
    print("Auto-test réussi" if not failures else "Auto-test en échec")
    return 1 if failures else 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--docs", type=Path, default=Path(__file__).resolve().parents[2] / "docs" / "egen")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    return self_test() if args.self_test else run(args.docs)


if __name__ == "__main__":
    sys.exit(main())
