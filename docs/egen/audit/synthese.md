# Synthèse de la phase P1 : audit technique

| | |
|---|---|
| **Date** | 21 décembre 2026 |
| **Base** | `eb786cf` (LangConfig) |
| **Périmètre** | Tâches T1.1 à T1.9 : backend, frontend, moteur, RAG et mémoire, outils, sécurité, extensibilité, exploitabilité, code expérimental et mort |
| **Méthode commune** | Chaque audit combine des **inventaires générés** (rejouables), la lecture du code et des **expériences** sur la pile locale ; les limites sont écrites dans chaque document |

## 1. Documents

| Tâche | Document | Résultat en une phrase |
|---|---|---|
| T1.1 | [backend.md](backend.md) | 295 routes, aucune authentifiée ; couplage circulaire `core` ↔ `services` ; 8 routes déclarées mais non montées |
| T1.2 | [frontend.md](frontend.md) | 70 558 lignes, 10 vues pilotées par un état ; `EventSource` incompatible avec un en-tête d'authentification ; adresse d'API fixée à la compilation |
| T1.3 | [moteur.md](moteur.md) | Exécution durable **absente** ; trois chemins d'exécution ; `tasks`, file, sessions : pas d'entité d'exécution unique |
| T1.4 | [rag-memoire.md](rag-memoire.md) | La recherche RAG est **inopérante** ; deux chaînes d'indexation disjointes ; embeddings en ligne dès qu'une clé existe |
| T1.5 | [outils.md](outils.md) | 21 outils classés par risque ; fichiers non confinés ; SQL injectable ; MCP par `npx -y` (6 définitions intégrées sur 19 inutilisables) |
| T1.6 | [securite.md](securite.md) | 21 menaces dont **exécution de code à distance sans authentification** par l'`eval` des workflows ; audit jamais écrit |
| T1.7 | [extensibilite.md](extensibilite.md) | Deux régimes de middleware ; filtre de rôle décoratif ; 14 points d'extension classés par risque de conflit |
| T1.8 | [exploitation.md](exploitation.md) | Arrêt brutal = exécution éternellement `in_progress` ; santé toujours 200 ; démarrage dégradé silencieux |
| T1.9 | [experimental.md](experimental.md) | 19 750 lignes (13 %) inatteignables ; décisions par élément |

Chiffres bruts : [routes.csv](routes.csv), [backend-inventaire.md](backend-inventaire.md), [frontend-inventaire.md](frontend-inventaire.md), [code-mort.md](code-mort.md).

## 2. Conclusion générale

LangConfig est une **bonne base de construction d'agents** (moteur, éditeur, persistance, événements normalisés) et une **mauvaise base d'exploitation** : il est conçu pour un seul utilisateur local qui relance l'application à la main. Les trois lacunes qui structurent notre plan :

1. **Aucune frontière de confiance** : pas d'authentification, pas d'acteur, pas d'espace de données, outils qui lisent tout le disque, `eval` contournable.
2. **Aucune robustesse** : un redémarrage perd les exécutions ; la santé ment ; le démarrage dégradé est silencieux.
3. **Aucune autonomie de déploiement** : pas de conteneur, modèle d'embeddings en ligne, serveurs MCP téléchargés à l'exécution.

## 3. Constats prioritaires (classés)

| Rang | Constat | Gravité | Tâche |
|---:|---|---|---|
| 1 | Exécution de code à distance sans authentification : `eval` d'expressions de workflow (démontré : accès à `subprocess.Popen`) | **Critique** | T4.8 |
| 2 | 295 routes sans authentification, dont lecture et écriture des clés de fournisseurs et réinitialisation des réglages | **Critique** | T4.1–T4.3 |
| 3 | `read_file`, `ls`, `glob`, `grep` non confinés (lecture de `.env`, clés) ; gabarits SQL injectables | **Critique / Haute** | T4.8 |
| 4 | Exécutions perdues et « éternelles » après un arrêt brutal ; file sans bail ni reprise | Haute | T3.4 |
| 5 | La recherche RAG ne fonctionne pas ; documents téléversés jamais relus | Haute | T7.5 |
| 6 | Embeddings partent vers `api.openai.com` malgré `OPENAI_BASE_URL` ; modèle codé en dur ; l'application ne s'importe pas sans modèle | Haute | T2.2, T2.12, T7.5 |
| 7 | Journal d'audit jamais écrit | Haute | T4.10 |
| 8 | Secret de webhook en clair et renvoyé par l'API ; signature facultative ; limiteur de débit contournable ; clé de chiffrement publique par défaut | Haute | T4.9, T4.12, T3.6 |
| 9 | Santé 200 base arrêtée ; démarrage dégradé silencieux ; arrêt sans délai borné | Haute | T8.4, T2.6, T3.8 |
| 10 | Aucun contexte d'identité ; filtre d'outils par rôle décoratif | Haute | T4.4, T4.6 |
| 11 | Environ 13 % du code inatteignable | Moyenne | T1.11 |
| 12 | `EventSource` et 14 `fetch` incompatibles avec une authentification par en-tête ; adresse d'API fixée à la compilation | Moyenne | T9.1, T2.3 |

## 4. Ce qui a été corrigé dans les documents pendant la phase
- État des lieux : superviseur et essaim **non actifs**, reprises **sans attente**, exécution durable **absente**, routes expérimentales **fermées par défaut**.
- Chiffres du dossier recalés sur les mesures (295 routes, 36 tables).
- Menaces M18 à M21 ajoutées.

## 5. Décisions prises ou précisées par la phase

| Décision | Contenu |
|---|---|
| ADR-006 | File à compléter = `background_tasks` |
| ADR-011 | Supprimer / fermer par défaut / conserver, par élément |
| ADR-018 | Entité `egen_runs` (révisée) |
| ADR-019, ADR-020 | Closes, avec dates de révision |
| ADR-023 | Flux authentifiés par en-tête, sans `EventSource` |
| ADR-024 | Environnement de migrations séparé pour le fork |

## 6. Ordre de travail recommandé pour la suite

1. **T1.10 puis T1.11** (retirer le code mort) : base plus petite et plus lisible avant de construire.
2. **P2** (déploiement autonome) et **P3** (fiabilité), sur `localhost` uniquement.
3. **P4 en priorité sur ses tâches critiques** : T4.1 à T4.3 (authentification) **et** le remplacement des `eval` (T4.8) avant toute exposition réseau, même interne.
4. Le reste suit le plan.

**Règle d'exposition :** aucune instance accessible par le réseau avant la fin de T4.1–T4.3 et du remplacement des `eval`.

## 7. Risques résiduels
- La pertinence de la recherche RAG n'a pas pu être mesurée (embeddings factices, disque limité) : à faire en T7.5.
- L'exécution de code à distance (M18) est démontrée sur la protection d'`eval`, pas par un workflow malveillant exécuté de bout en bout (choix volontaire).
- Les délais de grâce de Docker et de Kubernetes n'ont pas été mesurés (un seul serveur, pas d'orchestrateur).
- Le comportement derrière un proxy inverse réel n'a pas été examiné.
