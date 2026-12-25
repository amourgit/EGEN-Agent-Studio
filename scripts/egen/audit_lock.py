# Copyright (c) 2026 CIVITAS. Tous droits réservés.
#
# Ce fichier fait partie d'EGEN Agent Studio. Voir NOTICE pour l'attribution
# à LangConfig (MIT) dont le projet est dérivé.
"""Audite le **verrouillage** (versions réellement installées dans l'image) avec la politique d'exceptions du dépôt.

Les exceptions gardent leur date d'expiration. Prérequis : ``pip-audit``. Code : 0 conforme, 1 refus, 2 erreur d'audit.
"""

from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def main() -> int:
    spec = importlib.util.spec_from_file_location("advisories", ROOT / "scripts/check-python-advisories.py")
    policy = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(policy)
    try:
        result = subprocess.run(
            [sys.executable, "-m", "pip_audit", "-r", str(ROOT / "backend/requirements.lock.txt"), "--require-hashes",
             "--disable-pip", "--format", "json", "--aliases", "on", "--progress-spinner", "off"],
            capture_output=True, text=True, timeout=600, check=False,
        )
        failures, accepted = policy.assess(
            json.loads(result.stdout),
            json.loads((ROOT / "security/dependency-exceptions.json").read_text(encoding="utf-8")),
            result.returncode,
            datetime.now(timezone.utc).date(),
        )
    except (OSError, ValueError, TypeError, subprocess.TimeoutExpired) as exc:
        print(f"AUDIT ERROR: {exc}", file=sys.stderr)
        return 2
    for decision in [*accepted, *failures]:
        print(decision)
    print(f"Verrouillage audité : {len(accepted)} accepté(s), {len(failures)} refus.")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
