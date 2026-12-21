# EGEN Agent Studio — Dossier documentaire

EGEN Agent Studio est la **couche agent** de l'écosystème CIVITAS/EGEN, construite à partir d'un fork de [LangConfig](https://github.com/LangConfig/langconfig) (licence MIT). Ce dossier est la référence du projet.

## Ordre de lecture

| # | Document | Question à laquelle il répond | Pour qui |
|---|---|---|---|
| 00 | [Document de projet](00-DOCUMENT-DE-PROJET.md) | Qu'est-ce que le projet, pourquoi, quel périmètre, quels critères de réussite ? | Tous |
| 01 | [État des lieux de LangConfig](01-ETAT-DES-LIEUX-LANGCONFIG.md) | Qu'existe-t-il déjà, qu'est-ce qui manque ? | Développeurs, architectes |
| 02 | [Architecture cible](02-ARCHITECTURE-CIBLE.md) | Comment la plateforme sera construite : composants, ports, flux de bout en bout | Développeurs, architectes |
| 03 | [Interfaces externes](03-INTERFACES-EXTERNES.md) | Comment on lui parle et comment elle agit : API, événements, MCP, contrat de connecteur | Développeurs, équipes des couches B et C |
| 04 | [Déploiement et exploitation](04-DEPLOIEMENT-ET-EXPLOITATION.md) | Comment on l'installe, la sauvegarde, la met à jour, la supervise | Opérateurs |
| 05 | [Sécurité](05-SECURITE.md) | Quelles menaces, quels contrôles | Tous |
| 06 | [Décisions d'architecture](06-DECISIONS-ARCHITECTURE.md) | Quels choix ont été faits et pourquoi | Développeurs, architectes |
| 07 | [Plan de travail](07-PLAN-DE-TRAVAIL.md) | Quelles tâches, dans quel ordre, avec quels critères de validation | Développeurs |
| 08 | [Suivi](08-SUIVI.md) | Où en est-on | Tous |
| 09 | [Licences et conformité](09-LICENCES-ET-CONFORMITE.md) | Qu'impose la licence, que reste-t-il à vérifier | Responsable du projet |
| 10 | [Glossaire](10-GLOSSAIRE.md) | Que signifie ce terme | Tous |

## L'essentiel en dix lignes

1. Trois couches : **A** agents (ce dépôt), **B** connecteurs (projet suivant), **C** métier (projet à part).
2. La couche A est **autonome** : infrastructure, déploiement et interfaces lui appartiennent.
3. Elle ne contient **aucune règle métier** ; elle publie des **ports** pour que la couche C s'y branche.
4. Elle publie un **contrat de connecteur** que la couche B respectera.
5. Point de départ : LangConfig, outil local mono-utilisateur sans authentification ni conteneurs.
6. Il faut donc construire : déploiement, exécution distribuée, sécurité, interfaces, observabilité.
7. 11 phases (P0 à P10), 122 tâches, chacune avec dépendances et critères de validation.
8. Aucun accès réseau avant la fin de l'authentification de toutes les routes (T4.1 à T4.3).
9. Tout le nouveau code est isolé dans `backend/egen/`, `src/egen/`, `deploy/` pour rester compatible avec l'amont.
10. Version 1.0 : critères listés au §12 du document 00.

## Dossiers prévus (créés au fil des tâches)

```
docs/egen/
├── audit/          rapports d'audit (phase P1)
├── api/            spécification OpenAPI /v1, événements, politique de version
├── connecteurs/    contrat de connecteur et guide
├── agents/         schéma des définitions en code
├── operations/     installation, mise à jour, sauvegarde, runbooks, variables
├── qualite/        stratégie de tests
└── rapports/       baseline, licences, résilience, charge, sécurité, recette
```

## Maintenir ce dossier

- Toute modification de périmètre commence par ce dossier, puis par le code.
- Une décision structurante s'écrit dans le document 06.
- Une tâche terminée se coche dans le document 08.
- Les liens entre documents sont vérifiés automatiquement (T10.7).
