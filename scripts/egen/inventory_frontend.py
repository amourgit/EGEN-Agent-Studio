#!/usr/bin/env python3
# Copyright (c) 2026 CIVITAS. Tous droits réservés.
#
# Ce fichier fait partie d'EGEN Agent Studio. Voir NOTICE pour l'attribution
# à LangConfig (MIT) dont le projet est dérivé.
"""Inventaire statique du frontend (tâche T1.2) : zones du code, appels d'API par zone, styles de communication réseau.

Rapproche les routes du backend (docs/egen/audit/routes.csv, produit par inventory_routes.py) des fichiers de `src/`
qui les appellent. Heuristique : recherche des chemins entre guillemets, `${...}` acceptés pour les paramètres.

Usage : python scripts/egen/inventory_frontend.py > docs/egen/audit/frontend-inventaire.md
        python scripts/egen/inventory_frontend.py --annotate docs/egen/audit/routes.csv   # ajoute la colonne zones_interface
"""

from __future__ import annotations

import argparse
import csv
import importlib.util
import re
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "src"
STYLES = {
    "apiClient (axios)": re.compile(r"\bapiClient\."),
    "fetch direct": re.compile(r"\bfetch\("),
    "EventSource": re.compile(r"new EventSource"),
    "flux lu à la main": re.compile(r"getReader\(\)"),
}


def load_ui_pattern():
    spec = importlib.util.spec_from_file_location("inventory_routes", ROOT / "scripts/egen/inventory_routes.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.ui_pattern


def client_methods(seen_paths: dict) -> dict[str, set[str]]:
    """Associe chaque méthode de `lib/api-client.ts` aux chemins d'API qu'elle appelle."""
    text = (SRC / "lib" / "api-client.ts").read_text(encoding="utf-8", errors="replace")
    starts = [(m.start(), m.group(1)) for m in re.finditer(r"^  (?:async )?([a-zA-Z0-9_]+)\(", text, re.M)]
    result: dict[str, set[str]] = {}
    for index, (pos, name) in enumerate(starts):
        end = starts[index + 1][0] if index + 1 < len(starts) else len(text)
        body = text[pos:end]
        found = {chemin for chemin, (_, pat) in seen_paths.items() if chemin != "/" and pat.search(body)}
        if found:
            result[name] = found
    return result


def zone_of(path: Path) -> str:
    parts = path.relative_to(SRC).parts
    if parts[0] in {"features", "components"} and len(parts) > 2:
        return f"{parts[0]}/{parts[1]}"
    return parts[0] if len(parts) > 1 else "(racine)"


def annotate(csv_path: Path, zones_by_path: dict[str, set[str]]) -> None:
    rows = list(csv.DictReader(csv_path.open(encoding="utf-8")))
    fields = [f for f in rows[0].keys() if f != "zones_interface"] + ["zones_interface"]
    for row in rows:
        row["zones_interface"] = "|".join(sorted(zones_by_path.get(row["chemin"], ())))
    with csv_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--annotate", type=Path, help="CSV des routes à enrichir de la colonne zones_interface")
    args = parser.parse_args()
    ui_pattern = load_ui_pattern()
    routes = list(csv.DictReader((ROOT / "docs/egen/audit/routes.csv").open(encoding="utf-8")))
    patterns = [(r["chemin"], r["module"], ui_pattern(r["chemin"])) for r in routes if r["methode"] == "GET" or True]
    seen_paths = {}
    for chemin, module, pat in patterns:
        if chemin != "/":
            seen_paths.setdefault(chemin, (module, pat))
    methods = client_methods(seen_paths)
    call_pattern = re.compile(r"\bapiClient\.([a-zA-Z0-9_]+)\(")
    definitions = {SRC / "lib" / "api-client.ts", SRC / "config" / "api.ts"}

    files = [p for ext in ("*.ts", "*.tsx") for p in SRC.rglob(ext) if "/egen/" not in p.as_posix()]
    zones: dict[str, dict] = defaultdict(lambda: {"files": 0, "loc": 0, "modules": defaultdict(set), "styles": defaultdict(int)})
    for path in sorted(files):
        text = path.read_text(encoding="utf-8", errors="replace")
        zone = zones[zone_of(path)]
        zone["files"] += 1
        zone["loc"] += sum(1 for line in text.splitlines() if line.strip())
        for name, pat in STYLES.items():
            if pat.search(text):
                zone["styles"][name] += 1
        if path in definitions:
            continue
        for chemin, (module, pat) in seen_paths.items():
            if pat.search(text):
                zone["modules"][module].add(chemin)
        for name in set(call_pattern.findall(text)):
            for chemin in methods.get(name, ()):
                zone["modules"][seen_paths[chemin][0]].add(chemin)

    print("# Inventaire du frontend (généré)\n")
    print("Fichier généré par `scripts/egen/inventory_frontend.py` ; ne pas modifier à la main.\n")
    total_files = sum(z["files"] for z in zones.values())
    total_loc = sum(z["loc"] for z in zones.values())
    print(f"## Zones du code (`src/`, hors `src/egen/`) : {total_files} fichiers, {total_loc} lignes de code\n")
    print("| Zone | Fichiers | Lignes de code | Chemins d'API repérés | Styles de communication (fichiers) |")
    print("|---|---:|---:|---:|---|")
    for name, z in sorted(zones.items(), key=lambda kv: -kv[1]["loc"]):
        count = sum(len(v) for v in z["modules"].values())
        styles = ", ".join(f"{k} : {v}" for k, v in sorted(z["styles"].items())) or "—"
        print(f"| `{name}` | {z['files']} | {z['loc']} | {count} | {styles} |")

    print(f"\nLe client central `lib/api-client.ts` définit {len(methods)} méthodes rattachées à au moins une route.")
    print("\n## Appels d'API par zone (modules backend touchés, nombre de chemins distincts)\n")
    for name, z in sorted(zones.items(), key=lambda kv: -kv[1]["loc"]):
        if not z["modules"]:
            continue
        detail = ", ".join(f"`{m}` ({len(p)})" for m, p in sorted(z["modules"].items(), key=lambda kv: -len(kv[1])))
        print(f"- **`{name}`** : {detail}")

    zones_by_path: dict[str, set[str]] = defaultdict(set)
    for zone_name, z in zones.items():
        for ps in z["modules"].values():
            for c in ps:
                zones_by_path[c].add(zone_name)
    if args.annotate:
        annotate(args.annotate.resolve(), zones_by_path)
        return
    all_used = {c for z in zones.values() for ps in z["modules"].values() for c in ps}
    print(f"\n## Couverture\n\n{len(all_used)} chemins sur {len(seen_paths)} sont repérés dans le code de l'interface.\n")
    unused = sorted(c for c in seen_paths if c not in all_used)
    print("### Chemins non repérés\n")
    by_mod = defaultdict(list)
    for c in unused:
        by_mod[seen_paths[c][0]].append(c)
    for mod, paths in sorted(by_mod.items()):
        print(f"- `{mod}` : " + ", ".join(f"`{p}`" for p in paths[:12]) + (f" … (+{len(paths) - 12})" if len(paths) > 12 else ""))


if __name__ == "__main__":
    main()
