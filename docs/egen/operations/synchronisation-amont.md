# Synchronisation avec l'amont (LangConfig)

| | |
|---|---|
| **Statut** | Politique en vigueur (T0.1, complétée par T0.9) |
| **Base figée** | Étiquette `upstream-eb786cf` → commit `eb786cf8efe0b6cc9e45d07362e66da6ec465424` (1er octobre 2026) |
| **Dépôt amont** | `https://github.com/LangConfig/langconfig.git`, remote Git `upstream` |
| **Décision associée** | ADR-002 dans [06-DECISIONS-ARCHITECTURE.md](../06-DECISIONS-ARCHITECTURE.md) |
| **Journaux** | [rapports/upstream-sync.md](../rapports/upstream-sync.md) (synchronisations), [rapports/modifications-amont.md](../rapports/modifications-amont.md) (fichiers amont modifiés) |

## 1. Principe
On ne suit **pas** `main` amont automatiquement. On examine les nouveautés et on reprend **par thème**, avec `git cherry-pick`, après lecture de chaque commit. Le code propre au fork est isolé (`backend/egen/`, `src/egen/`, `deploy/`, `docs/egen/`), ce qui rend les reprises simples.

## 2. Mise en place (déjà faite)
```
git remote add upstream https://github.com/LangConfig/langconfig.git
git tag -a upstream-eb786cf eb786cf -m "Base amont LangConfig figée"
```

## 3. Cadence
| Fréquence | Action |
|---|---|
| **Immédiate** | Un correctif de sécurité amont (avis de dépendance, correction de vulnérabilité) est examiné dès qu'il est connu |
| **Chaque mois** (début de mois) | Revue de `git log upstream-<base>..upstream/main` et des branches amont utiles ; reprise des corrections de bogues du moteur d'exécution ; décision sur les nouvelles fonctions |
| **Avant chaque version du fork** | Dernière revue : on ne publie pas une version en ignorant un correctif de sécurité amont connu |

## 4. Critères de reprise
| Catégorie | Décision par défaut |
|---|---|
| Correctif de sécurité | **Reprendre** |
| Correction de bogue dans le moteur d'agents, les workflows, la persistance, l'API | **Reprendre** si elle ne contredit pas le plan |
| Mise à jour de dépendance | Reprendre, puis régénérer le verrouillage (voir [mise-a-jour-dependances.md](mise-a-jour-dependances.md)) |
| Nouvelle fonction servant le plan (exécution durable, serveur MCP, etc.) | Évaluer avec la tâche concernée : reprendre plutôt que réécrire |
| Fonction expérimentale ou hors plan (Tauri, harnais Codex, présentations…) | **Ne pas reprendre** (ADR-011), noter la décision |
| Refonte lourde d'interface (changement de version majeure d'une bibliothèque) | Reprendre seulement par tâche dédiée du plan |

## 5. Procédure
1. Créer une branche : `egen/sync-<AAAA-MM>`.
2. Lister : `git fetch upstream && git log --oneline upstream-eb786cf..upstream/main` (remplacer l'étiquette par la plus récente).
3. Pour chaque commit retenu : `git cherry-pick <commit>` (ou `--no-commit` pour regrouper).
4. **Conflit** : regarder les fichiers touchés.
   - `package-lock.json` : ne pas fusionner à la main ; garder la version du fork puis `npm install --package-lock-only`.
   - `backend/requirements.txt` : reprendre l'intention, puis `scripts/egen/lock_python.sh`.
   - Autre fichier : résoudre à la main, en conservant les en-têtes de copyright amont.
5. Lancer **toute** la suite de contrôles (voir `CONTRIBUTING-EGEN.md`).
6. Noter dans `rapports/upstream-sync.md` : date, commits repris, commits écartés avec la raison, conflits et résolution.
7. Si un fichier amont est modifié au-delà de la reprise, l'ajouter à `rapports/modifications-amont.md`.
8. Quand un ensemble cohérent est traité, créer l'étiquette `upstream-<commit>` du dernier commit amont examiné (l'ancienne est conservée).

## 6. Essai de la procédure (T0.9)
Le 19 décembre 2026, essai dans un espace de travail jetable : 7 commits de sécurité réels de l'amont (branches Dependabot) ont été repris. **6 appliqués sans conflit** ; **1 en conflit** (`e9288d8`, montée de `vite` et `@vitejs/plugin-react`, qui modifie 112 fichiers dont `package.json` et `package-lock.json`) : à traiter en tâche dédiée (voir T0.10). Détail : [rapports/upstream-sync.md](../rapports/upstream-sync.md).
