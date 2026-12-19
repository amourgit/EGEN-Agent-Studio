#!/usr/bin/env python3
# Copyright (c) 2026 CIVITAS. Tous droits réservés.
#
# Ce fichier fait partie d'EGEN Agent Studio. Voir NOTICE pour l'attribution
# à LangConfig (MIT) dont le projet est dérivé.
"""Contrôle de l'intégrité de la licence et de l'attribution (tâche T0.2).

Vérifie quatre règles :

1. Le fichier LICENSE est identique à celui de la base amont figée.
2. Tout fichier de la base amont qui portait un en-tête « Copyright (c) 2025 Cade Russell »
   le porte toujours (un fichier supprimé ou renommé n'est pas contrôlé).
3. Le fichier NOTICE existe et cite LangConfig, son auteur et le commit de base.
4. Tout fichier de code des dossiers propres au fork porte l'en-tête CIVITAS.

Usage :
    python scripts/egen/check_license_integrity.py                # contrôle du dépôt courant
    python scripts/egen/check_license_integrity.py --self-test    # auto-test sur un dépôt temporaire
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
import tempfile
from pathlib import Path

DEFAULT_BASELINE = "upstream-eb786cf"
UPSTREAM_MARK = "Copyright (c) 2025 Cade Russell"
EGEN_HEADER = re.compile(r"Copyright \(c\) 20\d\d CIVITAS")
CODE_EXTENSIONS = (".py", ".ts", ".tsx", ".js", ".jsx")
EGEN_CODE_PREFIXES = ("backend/egen/", "src/egen/", "scripts/egen/", "sdk/")
HEADER_WINDOW = 800  # nombre de caractères examinés en début de fichier
NOTICE_REQUIRED = ("LangConfig", "Cade Russell", "eb786cf")


def git(repo: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess[bytes]:
    result = subprocess.run(["git", *args], cwd=repo, capture_output=True, check=False)
    if check and result.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)} a échoué : {result.stderr.decode('utf-8', 'replace').strip()}")
    return result


def head_of(data: bytes) -> str:
    return data[: HEADER_WINDOW * 4].decode("utf-8", "replace")[:HEADER_WINDOW]


def check_license_unchanged(repo: Path, baseline: str) -> list[str]:
    reference = git(repo, "show", f"{baseline}:LICENSE").stdout
    current_path = repo / "LICENSE"
    if not current_path.exists():
        return ["LICENSE est absent."]
    if current_path.read_bytes() != reference:
        return [f"LICENSE a été modifié par rapport à la base amont ({baseline})."]
    return []


def check_upstream_headers(repo: Path, baseline: str) -> tuple[list[str], int, int]:
    pathspecs = [f"*{ext}" for ext in CODE_EXTENSIONS]
    found = git(repo, "grep", "-l", "-F", "-e", UPSTREAM_MARK, baseline, "--", *pathspecs, check=False)
    paths = []
    for line in found.stdout.decode("utf-8", "replace").splitlines():
        _, _, path = line.partition(":")
        if path:
            paths.append(path)

    errors: list[str] = []
    verified = 0
    skipped = 0
    for path in paths:
        original = git(repo, "show", f"{baseline}:{path}").stdout
        if UPSTREAM_MARK not in head_of(original):
            continue  # la mention n'était pas dans l'en-tête de ce fichier
        current = repo / path
        if not current.is_file():
            skipped += 1
            continue
        if UPSTREAM_MARK not in head_of(current.read_bytes()):
            errors.append(f"En-tête de copyright amont supprimé ou modifié : {path}")
        else:
            verified += 1
    return errors, verified, skipped


def check_notice(repo: Path) -> list[str]:
    notice = repo / "NOTICE"
    if not notice.is_file():
        return ["NOTICE est absent."]
    text = notice.read_text(encoding="utf-8", errors="replace")
    return [f"NOTICE ne mentionne pas « {needle} »." for needle in NOTICE_REQUIRED if needle not in text]


def check_egen_headers(repo: Path) -> tuple[list[str], int]:
    listing = git(repo, "ls-files", "--cached", "--others", "--exclude-standard").stdout
    errors: list[str] = []
    checked = 0
    for raw in listing.decode("utf-8", "replace").splitlines():
        if not raw.startswith(EGEN_CODE_PREFIXES) or not raw.endswith(CODE_EXTENSIONS):
            continue
        path = repo / raw
        if not path.is_file() or path.stat().st_size == 0:
            continue
        checked += 1
        if not EGEN_HEADER.search(head_of(path.read_bytes())):
            errors.append(f"En-tête « Copyright (c) <année> CIVITAS » manquant : {raw}")
    return errors, checked


def run_checks(repo: Path, baseline: str) -> int:
    if git(repo, "rev-parse", "--verify", "--quiet", f"{baseline}^{{commit}}", check=False).returncode != 0:
        print(f"ERREUR : la référence « {baseline} » est introuvable. Récupérer les étiquettes : git fetch --tags")
        return 2

    errors: list[str] = []

    license_errors = check_license_unchanged(repo, baseline)
    errors += license_errors
    print("LICENSE identique à la base amont" if not license_errors else "LICENSE : ÉCHEC")

    header_errors, verified, skipped = check_upstream_headers(repo, baseline)
    errors += header_errors
    print(f"En-têtes amont : {verified} fichiers vérifiés, {skipped} supprimés ou renommés (non contrôlés)")

    notice_errors = check_notice(repo)
    errors += notice_errors
    print("NOTICE présent et complet" if not notice_errors else "NOTICE : ÉCHEC")

    egen_errors, checked = check_egen_headers(repo)
    errors += egen_errors
    print(f"En-têtes CIVITAS : {checked} fichiers de code propres au fork vérifiés")

    for message in errors:
        print(f"ERREUR : {message}")
    return 1 if errors else 0


# --------------------------------------------------------------------------------------
# Auto-test : vérifie que le contrôle réussit quand tout est conforme et échoue sinon.
# --------------------------------------------------------------------------------------

UPSTREAM_PY = f"# {UPSTREAM_MARK} (Ghost Peony)\n#\n# Licence MIT\n\nprint('amont')\n"
EGEN_PY = "# Copyright (c) 2026 CIVITAS. Tous droits réservés.\n\nprint('egen')\n"
NOTICE_OK = "LangConfig - Cade Russell - base eb786cf\n"


def _write(repo: Path, relative: str, content: str) -> None:
    path = repo / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def self_test() -> int:
    failures: list[str] = []

    def expect(name: str, repo: Path, expected_code: int) -> None:
        # Les sorties du contrôle sont masquées pendant l'auto-test.
        import contextlib
        import io

        with contextlib.redirect_stdout(io.StringIO()):
            code = run_checks(repo, "base")
        if code != expected_code:
            failures.append(f"{name} : code {code} obtenu, {expected_code} attendu")

    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp)
        git(repo, "init", "-q")
        git(repo, "config", "user.email", "test@example.invalid")
        git(repo, "config", "user.name", "test")
        _write(repo, "LICENSE", "MIT License\n\nCopyright (c) 2025 Cade Russell (Ghost Peony)\n")
        _write(repo, "backend/amont.py", UPSTREAM_PY)
        git(repo, "add", "-A")
        git(repo, "commit", "-q", "-m", "base")
        git(repo, "tag", "base")

        _write(repo, "NOTICE", NOTICE_OK)
        _write(repo, "backend/egen/nouveau.py", EGEN_PY)
        expect("cas conforme", repo, 0)

        _write(repo, "LICENSE", "MIT License\n\nCopyright (c) 2026 Quelqu'un d'autre\n")
        expect("LICENSE modifié", repo, 1)
        git(repo, "checkout", "-q", "--", "LICENSE")
        expect("LICENSE restauré", repo, 0)

        _write(repo, "backend/amont.py", "print('amont sans en-tête')\n")
        expect("en-tête amont supprimé", repo, 1)
        _write(repo, "backend/amont.py", UPSTREAM_PY)
        expect("en-tête amont restauré", repo, 0)

        (repo / "backend/amont.py").unlink()
        expect("fichier amont supprimé (non contrôlé)", repo, 0)
        _write(repo, "backend/amont.py", UPSTREAM_PY)

        (repo / "NOTICE").unlink()
        expect("NOTICE absent", repo, 1)
        _write(repo, "NOTICE", "texte sans attribution\n")
        expect("NOTICE sans attribution", repo, 1)
        _write(repo, "NOTICE", NOTICE_OK)

        _write(repo, "backend/egen/sans_entete.py", "print('oups')\n")
        expect("nouveau fichier sans en-tête CIVITAS", repo, 1)
        (repo / "backend/egen/sans_entete.py").unlink()
        expect("retour à la conformité", repo, 0)

        _write(repo, "scripts/ailleurs.py", "print('hors dossiers du fork')\n")
        expect("fichier hors dossiers du fork ignoré", repo, 0)

    for message in failures:
        print(f"ÉCHEC auto-test : {message}")
    print("Auto-test réussi" if not failures else "Auto-test en échec")
    return 1 if failures else 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--repo", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--baseline", default=DEFAULT_BASELINE)
    parser.add_argument("--self-test", action="store_true", help="exécuter l'auto-test sur un dépôt temporaire")
    args = parser.parse_args()
    if args.self_test:
        return self_test()
    return run_checks(args.repo, args.baseline)


if __name__ == "__main__":
    sys.exit(main())
