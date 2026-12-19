# Modifications des fichiers issus de LangConfig

Liste vivante des fichiers de l'amont modifiés dans ce fork (voir [02-ARCHITECTURE-CIBLE.md](../02-ARCHITECTURE-CIBLE.md) §6 et la tâche T0.9 du plan). Chaque ligne indique le fichier, la raison, la tâche et le commit.

| Fichier | Modification | Raison | Tâche |
|---|---|---|---|
| `.gitignore` | Ajout de l'exception `!docs/egen/` | L'amont ignore tout `docs/` sauf une liste blanche ; le dossier documentaire du fork doit être suivi par Git | T0.0 |
| `ruff.toml` | Ajout des scripts `scripts/egen/*.py` à la liste `include` | L'amont ne contrôle que les fichiers listés ; le script du fork doit l'être | T0.2 |
| `package.json` | `katex` porté à `^0.19.1` et ajout de `overrides.katex` ; versions de sécurité reprises de l'amont (`vite`, `cross-spawn`, `dompurify`, `follow-redirects`, `source-map-js`, `shell-quote`, `concurrently`) | Avis de sécurité (constat F1) | T0.10 |
| `package-lock.json` | Régénéré par les mises à jour ci-dessus et `npm audit fix` | Idem | T0.10 |

Fichiers **ajoutés** par le fork (non issus de l'amont) à la racine ou hors dossiers `egen/` : `NOTICE`, `.github/workflows/egen-compliance.yml`.
