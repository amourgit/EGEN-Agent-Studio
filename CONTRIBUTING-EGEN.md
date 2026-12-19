# Règles de travail — EGEN Agent Studio

Ce fichier complète `CONTRIBUTING.md` (hérité de LangConfig). En cas de différence, **celui-ci** s'applique au fork.
Référentiel unique : [`docs/egen/`](docs/egen/README.md). On code selon la documentation et le fichier de suivi, et rien d'autre.

## 1. Où va quoi

| Contenu | Dossier |
|---|---|
| Code backend propre au fork | `backend/egen/` (tests dans `backend/tests/egen/`) |
| Interface propre au fork | `src/egen/` |
| Déploiement | `deploy/` |
| SDK | `sdk/` |
| Scripts d'outillage | `scripts/egen/` |
| Documentation | `docs/egen/` |
| Fichiers issus de LangConfig | Modification **minimale**, notée dans `docs/egen/rapports/modifications-amont.md` |

## 2. Branches
- Aucune modification directe de `main`. Chaque phase du plan a une branche : `egen/p<phase>-<sujet>` (ex. `egen/p0-cadrage-socle`, `egen/p2-deploiement`).
- Une tâche de longue durée peut avoir sa sous-branche : `egen/t<tâche>-<sujet>` (ex. `egen/t3-4-file-durable`).
- La fusion dans `main` se fait par demande de fusion, après relecture du responsable, quand la suite de contrôles passe.

## 3. Commits
Format : `type(egen): sujet à l'impératif court (T<n>.<m>)`

Types : `feat` (fonction), `fix` (correction), `docs`, `test`, `build` (images, dépendances), `ci`, `chore` (outillage), `refactor`, `sec` (sécurité).
Un sujet par commit. Le corps explique le **pourquoi** et ce qui a été vérifié.

## 4. Avant chaque envoi : toute la suite de contrôles sur tout le dépôt
Pas seulement les fichiers modifiés. Un test laissé en échec n'est jamais poussé.

```
python -m ruff check .
cd backend && python -m pytest
npm run check:interfaces
npm run build
npm run test:hermes
python scripts/egen/check_license_integrity.py
python scripts/egen/check_suivi.py
scripts/egen/check_lock.sh
```
Contrôles ajoutés par les phases suivantes (audit des dépendances, images, intégration, cohérence de la documentation) : ils rejoignent cette liste dès leur création.

## 5. Définition de « terminé »
Une tâche est terminée quand :
1. Tous ses critères de validation (plan) sont vrais, avec preuve.
2. Les tests nécessaires sont écrits et passent, **y compris les cas d'erreur**.
3. La suite de contrôles complète passe.
4. `docs/egen/08-SUIVI.md` est à jour.
5. La documentation concernée est à jour.

## 6. Qualité du code ajouté
- Python 3.12, typage des signatures publiques, aucun secret en dur, journalisation sans données sensibles.
- Tout comportement nouveau a un test. Tout contrat externe (API, événements, manifestes) a un test de contrat.
- Les réglages passent par la configuration validée (`EGEN_*`), pas par des constantes en dur.
- Un nouveau fichier de code dans les dossiers propres au fork porte l'en-tête décrit dans `docs/egen/operations/licence-et-en-tetes.md` (contrôlé automatiquement).

## 7. Dépendances
Installation : `pip install --require-hashes -r backend/requirements.lock.txt` et `npm ci`. Toute modification passe par la procédure de `docs/egen/operations/mise-a-jour-dependances.md` (intention + verrouillage commités ensemble, `scripts/egen/check_lock.sh`).

## 8. Décisions
Toute décision structurante s'écrit dans `docs/egen/06-DECISIONS-ARCHITECTURE.md`. En cas de choix ouvert : retenir la solution la plus sûre et la plus fiable, couvrant tous les cas, l'écrire, puis avancer.
