# Modifications des fichiers issus de LangConfig

Liste vivante des fichiers de l'amont modifiés dans ce fork (voir [02-ARCHITECTURE-CIBLE.md](../02-ARCHITECTURE-CIBLE.md) §6 et la tâche T0.9 du plan). Chaque ligne indique le fichier, la raison, la tâche et le commit.

| Fichier | Modification | Raison | Tâche |
|---|---|---|---|
| `.gitignore` | Ajout de l'exception `!docs/egen/` | L'amont ignore tout `docs/` sauf une liste blanche ; le dossier documentaire du fork doit être suivi par Git | T0.0 |
| `ruff.toml` | Ajout de `scripts/egen/check_license_integrity.py` à la liste `include` | L'amont ne contrôle que les fichiers listés ; le script du fork doit l'être | T0.2 |

Fichiers **ajoutés** par le fork (non issus de l'amont) à la racine ou hors dossiers `egen/` : `NOTICE`, `.github/workflows/egen-compliance.yml`.
