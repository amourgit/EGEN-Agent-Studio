# Synchronisation avec l'amont (LangConfig)

| | |
|---|---|
| **Statut** | Procédure initiale (T0.1) — sera complétée par T0.9 (cadence, critères, journal) |
| **Base figée** | Étiquette `upstream-eb786cf` → commit `eb786cf8efe0b6cc9e45d07362e66da6ec465424` (1er octobre 2026) |
| **Dépôt amont** | `https://github.com/LangConfig/langconfig.git`, remote Git `upstream` |

## Principe
On ne suit **pas** `main` amont automatiquement (ADR-002). On examine les nouveautés et on reprend **par thème**, avec `git cherry-pick`, après avoir lu le détail de chaque commit.

## Mise en place (déjà faite sur ce fork)
```
git remote add upstream https://github.com/LangConfig/langconfig.git
git tag -a upstream-eb786cf eb786cf -m "Base amont LangConfig figée"
```

## Voir ce qui est nouveau côté amont
```
git fetch upstream
git log --oneline upstream-eb786cf..upstream/main
git diff --stat upstream-eb786cf upstream/main
```

## Reprendre un correctif
```
git cherry-pick <commit>        # un commit à la fois, par thème
# résoudre les conflits, puis lancer TOUTE la suite de contrôles (voir 07-PLAN-DE-TRAVAIL.md §0)
```
Après reprise : mettre à jour `docs/egen/rapports/modifications-amont.md` si un fichier amont est touché, et déplacer l'étiquette de référence **uniquement** quand un ensemble cohérent de commits est entièrement traité (nouvelle étiquette `upstream-<commit>`, l'ancienne est conservée).

## Priorités
1. Correctifs de sécurité : examinés immédiatement.
2. Corrections de bogues touchant le moteur d'exécution : examinées chaque mois.
3. Nouvelles fonctionnalités : examinées chaque mois, reprises seulement si elles servent le plan.
