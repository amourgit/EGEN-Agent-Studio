#!/usr/bin/env python3
# Copyright (c) 2026 CIVITAS. Tous droits réservés.
#
# Ce fichier fait partie d'EGEN Agent Studio. Voir NOTICE pour l'attribution
# à LangConfig (MIT) dont le projet est dérivé.
"""Génère ou vérifie `docs/egen/operations/variables.md` (tâche T2.6).

Usage : python scripts/egen/gen_variables_doc.py          # écrit le fichier
        python scripts/egen/gen_variables_doc.py --check  # échoue si le fichier n'est pas à jour
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
from egen.config.docs import render_markdown  # noqa: E402

TARGET = ROOT / "docs" / "egen" / "operations" / "variables.md"


def main() -> int:
    content = render_markdown()
    if "--check" in sys.argv:
        if not TARGET.is_file() or TARGET.read_text(encoding="utf-8") != content:
            print("ERREUR : docs/egen/operations/variables.md n'est pas à jour. Lancer scripts/egen/gen_variables_doc.py")
            return 1
        print("variables.md est à jour")
        return 0
    TARGET.write_text(content, encoding="utf-8")
    print(f"Écrit : {TARGET.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
