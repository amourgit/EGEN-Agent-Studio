# Plan de travail

| | |
|---|---|
| **Statut** | Plan de référence — révision 1 |
| **Date** | 18 décembre 2026 |
| **Portée** | Couche A uniquement (voir [00-DOCUMENT-DE-PROJET.md](00-DOCUMENT-DE-PROJET.md)) |
| **Suivi** | L'avancement de chaque tâche est dans [08-SUIVI.md](08-SUIVI.md) |

---

## 0. Règles de travail

1. **Un seul référentiel :** on code selon cette documentation et le fichier de suivi, et rien d'autre. Un besoin non prévu est d'abord ajouté ici (avec identifiant, dépendances, validation), puis traité.
2. **Ordre :** les tâches se traitent dans l'ordre des phases, en respectant « Dépend de ». Les tâches marquées ∥ (parallélisables) peuvent avancer en même temps que leurs voisines de phase.
3. **Fin de tâche :** une tâche est terminée quand ses **critères de validation** sont tous vrais et que le suivi est mis à jour.
4. **Validation complète avant chaque envoi :** avant tout `push`, toute la suite de contrôles est exécutée sur l'ensemble du dépôt, pas seulement sur les fichiers modifiés. Un test laissé en échec n'est jamais poussé. Suite minimale :
   - `python -m ruff check .`
   - `cd backend && python -m pytest`
   - `npm run check:interfaces`, `npm run build`, `npm run test:hermes`
   - `npm audit --audit-level=low`
   - contrôles ajoutés par les phases suivantes (images, scan, intégration, liens de la documentation)
5. **Envoi :** chaque tâche terminée est poussée proprement sur `main` (un sujet par commit, message clair, référence à l'identifiant de tâche), puis on enchaîne immédiatement la tâche suivante.
6. **Décisions ouvertes :** on retient la recommandation qui privilégie la **sécurité** et la **fiabilité** en couvrant tous les cas, on l'inscrit dans [06-DECISIONS-ARCHITECTURE.md](06-DECISIONS-ARCHITECTURE.md) puis on avance.
7. **Aller au bout :** une tâche commencée est menée à son terme avant de passer à la suivante.
8. **Modification de fichier amont :** toute modification d'un fichier issu de LangConfig est notée dans `docs/egen/rapports/modifications-amont.md`.
9. **Vérifier avant de coder :** là où l'état de LangConfig est marqué ❓ dans l'état des lieux, la première étape de la tâche est de le constater et de consigner le résultat.

### Format d'une tâche
- **Objet** : ce qui est fait.
- **Dépend de** : tâches à terminer avant.
- **Livrables** : fichiers, code, documents produits.
- **Validation** : critères vérifiables de fin de tâche.

---

# PHASE P0 — Cadrage et socle du dépôt

### T0.0 — Dossier documentaire initial *(fait)*
- **Objet** : rédiger les documents `docs/egen/00` à `10` et le suivi.
- **Livrables** : ce dossier.
- **Validation** : documents présents, liens valides.

### T0.1 — Figer la base amont
- **Objet** : étiqueter le commit de départ, déclarer le dépôt amont.
- **Dépend de** : —
- **Livrables** : étiquette `upstream-eb786cf` ; remote `upstream` ; procédure dans `docs/egen/operations/synchronisation-amont.md`.
- **Validation** : `git tag` montre l'étiquette ; `git remote -v` montre `origin` et `upstream`.

### T0.2 — Conformité de licence et attribution
- **Objet** : conserver la licence MIT et les mentions de droits d'auteur de LangConfig ; poser les règles d'attribution.
- **Dépend de** : T0.1
- **Livrables** : `LICENSE` inchangé ; fichier `NOTICE` (attribution à Cade Russell / Ghost Peony, rappel MIT, liste des composants tiers renvoyant à T0.6) ; règle : ne jamais retirer les en-têtes de copyright des fichiers amont ; en-tête type pour les nouveaux fichiers.
- **Validation** : `NOTICE` présent ; un contrôle automatique vérifie que `LICENSE` est inchangé et que les en-têtes amont subsistent.

### T0.3 — Conventions de dépôt
- **Objet** : fixer les conventions de travail.
- **Dépend de** : T0.1
- **Livrables** : structure de dossiers (`backend/egen/`, `src/egen/`, `deploy/`, `docs/egen/`) créée avec fichiers d'amorce ; `CONTRIBUTING-EGEN.md` (format des commits, nommage des branches, revue) ; modèle de demande de fusion ; fichier `CODEOWNERS`.
- **Validation** : dossiers présents ; conventions documentées ; modèle de demande de fusion actif.

### T0.4 — Fichier de suivi vivant
- **Objet** : maintenir [08-SUIVI.md](08-SUIVI.md) (état de chaque tâche, journal).
- **Dépend de** : T0.0
- **Livrables** : règle de mise à jour décrite en tête du suivi ; contrôle de cohérence (script) vérifiant que chaque tâche du plan existe dans le suivi et inversement.
- **Validation** : le script de cohérence passe en intégration continue.

### T0.5 — Reproduire la base de référence
- **Objet** : installer LangConfig tel quel, lancer toute la suite de contrôles, consigner le résultat.
- **Dépend de** : T0.1
- **Livrables** : `docs/egen/rapports/baseline.md` : versions (Python, Node, PostgreSQL), commandes exécutées, résultat de chaque contrôle, tests en échec éventuels **listés sans être corrigés silencieusement**, durée d'installation.
- **Validation** : l'application démarre (API + interface), un workflow d'exemple s'exécute avec un modèle local ou un faux fournisseur, le rapport est complet.

### T0.6 — Inventaire des dépendances et de leurs licences
- **Statut** : différée sur décision du responsable (« le code d'abord »), à reprendre avant toute distribution à des tiers et au plus tard avant T10.8.
- **Objet** : lister toutes les dépendances Python et JavaScript (directes et indirectes) avec leur licence.
- **Dépend de** : T0.5
- **Livrables** : `docs/egen/rapports/licences-dependances.csv` ; classement : permissive / copyleft faible / copyleft fort / inconnue ; décision pour chaque cas non permissif ; mise à jour de [09-LICENCES-ET-CONFORMITE.md](09-LICENCES-ET-CONFORMITE.md).
- **Validation** : aucune dépendance « inconnue » non examinée ; décisions écrites.

### T0.7 — Inventaire des ressources non code
- **Statut** : différée sur décision du responsable (« le code d'abord »), à reprendre avant toute distribution à des tiers et au plus tard avant T10.8.
- **Objet** : recenser polices, icônes, images, modèles d'IA (ex. modèle d'embeddings), jeux de données, avec leurs conditions d'usage.
- **Dépend de** : T0.5
- **Livrables** : `docs/egen/rapports/ressources.md`.
- **Validation** : chaque ressource a une source, une licence ou condition, et une décision (garder / remplacer).

### T0.8 — Verrouillage des dépendances
- **Objet** : rendre les installations reproductibles.
- **Dépend de** : T0.5
- **Livrables** : fichier de verrouillage Python avec empreintes (outil au choix, consigné en ADR si nécessaire) ; `package-lock.json` maintenu ; politique de mise à jour (fréquence, qui, comment) dans `docs/egen/operations/mise-a-jour-dependances.md`.
- **Validation** : une installation depuis un environnement vide à partir des seuls fichiers verrouillés réussit et passe les tests ; deux installations successives donnent les mêmes versions.

### T0.9 — Politique de synchronisation avec l'amont
- **Objet** : définir comment reprendre les évolutions de LangConfig.
- **Dépend de** : T0.1, T0.3
- **Livrables** : `docs/egen/operations/synchronisation-amont.md` (cadence mensuelle, critères de reprise, procédure par cherry-pick, correctifs de sécurité immédiats) ; `docs/egen/rapports/modifications-amont.md` (liste vivante des fichiers amont modifiés) ; `docs/egen/rapports/upstream-sync.md` (journal).
- **Validation** : une synchronisation d'essai (reprise d'un commit amont réel ou simulé) suit la procédure sans conflit non documenté.

### T0.10 — Traiter les avis de sécurité de la base de référence
- **Dépend de** : T0.5, T0.8
- **Objet** : le 18 décembre 2026, `npm audit` sur la base amont signale 14 paquets vulnérables (4 critiques, 5 élevés, 1 modéré, 4 faibles ; dont `vite`, `shell-quote`, `cross-spawn`, `concurrently`, `react-router`, `react-router-dom`, `dompurify`, `follow-redirects`, `source-map-js`) parce que des avis ont été publiés depuis le commit de base. Le contrôle correspondant de l'intégration continue échoue donc sur la base elle-même. Mettre à jour les versions concernées, en s'appuyant sur la politique de `docs/egen/operations/mise-a-jour-dependances.md` ; faire le même constat et le même traitement côté Python (audit des dépendances résolues).
- **Livrables** : dépendances mises à jour (ou exception motivée dans `security/`) ; verrouillages régénérés ; rapport `docs/egen/rapports/avis-securite-baseline.md`.
- **Validation** : `npm audit --audit-level=low` et l'audit Python de la CI passent (ou chaque exception restante est motivée, bornée dans le temps et acceptée) ; toute la suite de contrôles passe, y compris la construction et les tests navigateur Hermes.

---

# PHASE P1 — Audit technique approfondi

> Chaque audit produit un document dans `docs/egen/audit/` et met à jour [01-ETAT-DES-LIEUX-LANGCONFIG.md](01-ETAT-DES-LIEUX-LANGCONFIG.md). Les points ❓ sont tous levés à la fin de la phase.

### T1.1 — Cartographie du backend
- **Dépend de** : T0.5
- **Objet** : table de toutes les routes (295 mesurées) : chemin, module, rôle, authentification requise, usage par l'interface, risque ; liste des services, des modèles (36) et des migrations (26) ; graphe de dépendances entre modules.
- **Livrables** : `docs/egen/audit/backend.md` ; `docs/egen/audit/routes.csv` (généré par script réutilisable en T4.3).
- **Validation** : toutes les routes déclarées sont dans le tableau (vérifié par script).

### T1.2 — Cartographie du frontend
- **Dépend de** : T0.5
- **Objet** : pages, composants, appels d'API par fonctionnalité, gestion d'état, dépendances lourdes, code expérimental.
- **Livrables** : `docs/egen/audit/frontend.md`.
- **Validation** : chaque fonctionnalité listée renvoie aux routes d'API qu'elle utilise.

### T1.3 — Audit du moteur agentique
- **Dépend de** : T0.5
- **Objet** : runtimes, fabrique d'agents profonds, exécuteur de workflows, graphe « orchestrateur », superviseur, essaim, état, points de sauvegarde. **Constater** : l'exécution durable (baux, génération, reprise) est-elle active ? le graphe orchestrateur est-il utilisé ? quel est le rapport entre « tâche » et « exécution » (ADR-018) ?
- **Constat de T0.5** : `POST /api/chat/message` répond 500 à cause d'un appel synchrone à `AsyncPostgresSaver` (F4) ; à qualifier (bogue d'amont, versions de LangGraph) et à contourner dans T5.2 par le chemin asynchrone.
- **Livrables** : `docs/egen/audit/moteur.md` ; décision ADR-018 confirmée ou révisée.
- **Validation** : chaque ❓ du §2 de l'état des lieux est tranché avec preuve (fichier, test ou expérience).

### T1.4 — Audit du RAG et de la mémoire
- **Dépend de** : T0.5
- **Objet** : ingestion, découpage, embeddings (modèle local, version), recherche, mémoire courte et longue, isolation entre projets.
- **Livrables** : `docs/egen/audit/rag-memoire.md`.
- **Validation** : un document est ingéré et retrouvé en recherche ; la dépendance à Internet des embeddings est documentée.

### T1.5 — Audit des outils et intégrations
- **Dépend de** : T0.5
- **Objet** : outils natifs, gestionnaire MCP, `http_request` et `public_http`, outils CLI, outils personnalisés, `fastapi-mcp`, routeur MCP mort.
- **Livrables** : `docs/egen/audit/outils.md` ; liste des outils avec effet (lecture / écriture / destructif) — base de T4.6.
- **Validation** : chaque outil natif a une classe de risque proposée ; usage de `public_http` tranché.

### T1.6 — Audit de sécurité de base
- **Dépend de** : T1.1
- **Objet** : authentification absente, CORS, limitation de débit, chiffrement et gestion de `APP_ENCRYPTION_KEY`, service d'audit et sa couverture, confinement de fichiers, sous-processus, journaux (fuite de secrets).
- **Livrables** : `docs/egen/audit/securite.md` ; mise à jour du modèle de menaces de [05-SECURITE.md](05-SECURITE.md).
- **Validation** : chaque menace M1 à M21 a un état constaté.

### T1.7 — Audit de l'extensibilité et des middlewares
- **Dépend de** : T1.3
- **Objet** : points d'extension, câblage effectif de chaque middleware, modèles d'agents, compétences.
- **Livrables** : `docs/egen/audit/extensibilite.md`.
- **Validation** : pour chaque middleware : « câblé », « disponible », ou « inutilisé ».

### T1.8 — Audit de l'exploitabilité
- **Dépend de** : T0.5
- **Objet** : journaux, santé, métriques, arrêt, cycle de vie des processus de fond, chargement de configuration.
- **Livrables** : `docs/egen/audit/exploitation.md`.
- **Validation** : comportement constaté lors d'un arrêt brutal et d'une panne de base.

### T1.9 — Audit du code expérimental et du code mort
- **Dépend de** : T1.1, T1.2
- **Objet** : Tauri, harnais Codex, Hermes, cerveau de plateforme, présentations, constructeur 3D, anciens exporteurs (`workflow_exporter_old.py`), routeurs non branchés, `TODO` bloquants.
- **Livrables** : `docs/egen/audit/experimental.md` avec une décision par élément : garder / désactiver / supprimer.
- **Validation** : décisions cohérentes avec ADR-011.

### T1.10 — Plan de transformation et clôture des décisions
- **Dépend de** : T1.1 à T1.9
- **Objet** : fixer le tableau conserver / adapter / développer / remplacer ; fixer les noms définitifs des tables ; clôturer les ADR « à confirmer » ; ajuster ce plan si l'audit le impose.
- **Livrables** : mise à jour de 01, 02, 06 et 07 ; `docs/egen/audit/synthese.md`.
- **Validation** : plus aucune décision « à confirmer » sans condition de révision datée.

### T1.11 — Retirer le code mort
- **Dépend de** : T1.9, T1.10
- **Objet** : supprimer ce que l'audit T1.9 a désigné **à supprimer** : 32 modules backend sans test (11 739 lignes, liste dans `audit/experimental.md` §2.1), le fichier masqué `api/schemas.py`, les fichiers frontend inatteignables (8 011 lignes) **sauf** `HITLApproval.tsx`, `ExecutionEventLog.tsx`, `WorkflowRunHistory.tsx` (à réemployer en T9.3), la coque Tauri (`src-tauri/`, `lib/tauri-backend.ts`, paquets `@tauri-apps/*` et script `tauri`), la page « Community », les six définitions de serveurs MCP intégrés inutilisables (`git`, `web`, `code_execution`, `time`, `test_runner`, `static_analyzer`), les dépendances `@tanstack/react-query` et `fastapi-mcp`. **Conserver** `services/audit_service.py` (base de T4.10). Faire en commits séparés par zone.
- **Livrables** : suppressions, verrouillages régénérés (`scripts/egen/lock_python.sh`, `npm install`), `rapports/modifications-amont.md` mis à jour, rapport `docs/egen/rapports/code-mort-retire.md` (lignes retirées avant/après).
- **Validation** : toute la suite de contrôles passe (731 tests backend ou leur nouveau nombre justifié, build, lint, types, tests Hermes, audits) ; `find_dead_code.py` ne liste plus que les éléments conservés volontairement ; le test de fumée de la base de référence réussit toujours.

---

# PHASE P2 — Construction, paquetage et déploiement autonome

> **Ordre de la phase (identique à l'ordre d'exécution) :** T2.1, T2.5, T2.6, T2.7, T2.8, T2.2, T2.3, T2.4, T2.9, T2.10, T2.11, T2.12, T2.13, T2.14. Les rôles, la configuration, les secrets et les migrations précèdent les images et le Compose complet ; les numéros sont conservés pour ne pas casser les références.

### T2.1 — Structure de déploiement
- **Dépend de** : T0.3
- **Objet** : créer `deploy/` (compose, docker, kubernetes, observability, scripts).
- **Livrables** : arborescence et README.
- **Validation** : arborescence documentée.

### T2.5 — Rôles de processus (`EGEN_ROLE`)
- **Dépend de** : T1.8
- **Objet** : extraire le démarrage actuel (API, 2 travailleurs, planificateur, surveillance de fichiers, gestionnaire de sessions, MCP) en rôles distincts.
- **Livrables** : `backend/egen/bootstrap/` ; points d'entrée par rôle ; rôle `all` compatible ; adaptation minimale de `main.py`.
- **Validation** : lancés séparément, `api` ne traite aucune tâche, `worker` n'écoute aucune requête HTTP (hors santé), `scheduler` seul déclenche les planifications ; le rôle `all` se comporte comme avant (test de non-régression).

### T2.6 — Configuration validée
- **Dépend de** : T1.8
- **Objet** : (audit T1.8 : `DEBUG` vrai par défaut, `ENVIRONMENT` par défaut `development`, variables inconnues ignorées, démarrage dégradé silencieux) `ENVIRONMENT` obligatoire, `DEBUG` faux hors développement, variables inconnues signalées, refus de démarrer en production si un composant indispensable échoue ;  configuration centralisée, typée, validée au démarrage, avec échec explicite.
- **Livrables** : module de réglages ; `.env.example` complété ; `docs/egen/operations/variables.md` généré.
- **Validation** : une valeur invalide ou un réglage obligatoire manquant empêche le démarrage avec un message clair (tests) ; toutes les variables sont documentées (contrôle automatique).

### T2.7 — Secrets
- **Dépend de** : T2.6
- **Objet** : support de `*_FILE`, `SecretProviderPort`, génération de clé à l'installation, procédure de rotation.
- **Livrables** : port + adaptateurs environnement et fichier ; `docs/egen/operations/secrets.md`.
- **Validation** : la plateforme démarre avec secrets uniquement par fichiers ; aucun secret en clair dans `docker inspect` ni dans les journaux (test).

### T2.8 — Migrations en production
- **Dépend de** : T2.5
- **Objet** : (ADR-024 : deux chaînes indépendantes, l'amont puis l'environnement `egen` avec sa table `alembic_version_egen` ; le contrôle de démarrage vérifie les deux versions)  service ponctuel `migrate` ; contrôle de version de schéma au démarrage ; procédures neuf / mise à jour.
- **Constat de T0.5** : `alembic upgrade head` échoue sur une base vide (F2) ; l'installation neuve crée le schéma depuis les modèles puis marque la révision courante, la mise à jour utilise `upgrade head`. Le service `migrate` doit gérer ces deux cas.
- **Livrables** : commande et service ; garde de démarrage ; `docs/egen/operations/migrations.md`.
- **Validation** : une base à l'ancien schéma fait refuser le démarrage ; après `migrate`, tout démarre ; la montée depuis la révision de base amont fonctionne (test).

### T2.2 — Image backend
- **Dépend de** : T0.8, T2.1
- **Objet** : `deploy/docker/backend.Dockerfile`.
- **Constat de T0.5** : importer l'application échoue sans le modèle d'embeddings HuggingFace (F3) ; le modèle doit être téléchargé et embarqué dans l'image à la construction, et la construction complète doit relancer `pip-audit` sur la résolution entière et le test d'embeddings optionnel.
- **Livrables** : construction en plusieurs étapes, Python 3.12, utilisateur non-root, dépendances figées, sonde de santé, volumes explicites, arguments de construction (navigateur, modèle d'embeddings), pas d'outils de développement.
- **Validation** : l'image se construit, démarre, répond sur `/healthz`, `docker run --read-only` fonctionne avec les volumes déclarés ; taille et temps de construction consignés.

### T2.3 — Image frontend
- **Dépend de** : T2.1
- **Objet** : compilation de l'interface et service statique ; adresse d'API injectée **à l'exécution**.
- **Livrables** : `deploy/docker/web.Dockerfile` et mécanisme de configuration d'exécution.
- **Validation** : la même image fonctionne avec deux adresses d'API différentes sans recompilation.

### T2.4 — Compose complet avec profils
- **Dépend de** : T2.2, T2.3, T2.5
- **Objet** : base + profils `redis`, `local-models`, `observability`, `proxy`.
- **Livrables** : `deploy/compose/*.yml`, exemple `.env`, README.
- **Validation** : `docker compose up` depuis un poste vierge produit une plateforme fonctionnelle ; chaque profil se lance seul ; un service ponctuel `migrate` précède les rôles (ADR-024) ; le backend reçoit `FORWARDED_ALLOW_IPS` limité au serveur web (ADR-026) et deux utilisateurs distincts ont des compteurs de débit distincts ; les secrets sont montés en fichiers et `scripts/egen/check_secrets.py` est rejoué sur les images officielles.

### T2.9 — Sauvegarde et restauration
- **Dépend de** : T2.8
- **Objet** : étendre `backup_database.py` : base, volumes de travail et d'artefacts ; script de restauration ; rétention.
- **Livrables** : scripts ; `docs/egen/operations/sauvegarde-restauration.md`.
- **Validation** : test automatique : sauvegarde → destruction → restauration → contrôle d'intégrité et exécution d'un agent ; l'étape tourne en intégration continue.

### T2.10 — Chaîne de livraison (CI/CD)
- **Dépend de** : T2.2, T2.3
- **Objet** : construire, scanner, inventorier, tester et publier les images.
- **Livrables** : flux de travail CI : contrôles complets, construction, scan de vulnérabilités, SBOM, tests d'intégration en conteneurs, publication sur un registre au moment d'une version, signature.
- **Validation** : une fusion sur `main` produit des images testées ; une étiquette de version publie des images signées avec SBOM.

### T2.11 — Versionnement et publication
- **Dépend de** : T2.10
- **Objet** : SemVer, `CHANGELOG`, notes de version, `GET /v1/version` (version, commit, schéma).
- **Livrables** : politique de version ; automatisation ; `CHANGELOG.md`.
- **Validation** : une version d'essai `0.1.0-egen` est publiée de bout en bout.

### T2.12 — Mode hors ligne
- **Dépend de** : T2.4, T2.6
- **Objet** : `EGEN_OFFLINE_MODE`, archives d'images, modèle d'embeddings embarqué, blocage des appels sortants.
- **Constat de T0.5** : l'application ne s'importe pas sans modèle d'embeddings (F3) : ce point est bloquant pour le mode hors ligne.
- **Livrables** : garde réseau applicative ; script d'export des images (`docker save`) ; `docs/egen/operations/hors-ligne.md`.
- **Validation** : sur une machine **sans accès Internet**, installation depuis les archives, agent de test avec modèle local fonctionnel ; toute tentative d'appel Internet est refusée et journalisée.

### T2.13 — Kubernetes
- **Dépend de** : T2.4, T2.8
- **Objet** : chart Helm (ou Kustomize).
- **Livrables** : `deploy/kubernetes/` : déploiements, tâche de migration, secrets, sondes, autoscaling, politiques réseau, limites de ressources ; exemple de base PostgreSQL.
- **Validation** : déploiement réussi sur un cluster de test (par exemple `kind`) ; `helm lint` passe.

### T2.14 — Procédures d'installation, de mise à jour et de retour arrière
- **Dépend de** : T2.9, T2.11
- **Objet** : runbooks pas à pas, testés par une personne qui n'a pas écrit le code.
- **Livrables** : `docs/egen/operations/installation.md`, `mise-a-jour.md`, `retour-arriere.md`.
- **Validation** : installation, mise à jour d'une version à la suivante, puis retour arrière réussis sur un environnement vierge en suivant **uniquement** les documents.

---

# PHASE P3 — Fiabilité d'exécution et montée en charge

### T3.1 — Rôles réellement répliquables
- **Dépend de** : T2.5
- **Objet** : vérifier et corriger tout état local qui empêche plusieurs répliques `api` ou `worker`.
- **Livrables** : liste des états locaux ; corrections ; test avec 2 `api` + 2 `worker`.
- **Validation** : une exécution lancée via une réplique `api`, traitée par un `worker`, suivie via une autre `api`, aboutit.

### T3.2 — Bus d'événements interchangeable
- **Dépend de** : T1.3, T3.1
- **Objet** : interface de bus ; adaptateurs PostgreSQL (outbox + `LISTEN/NOTIFY`), mémoire (tests), Redis (optionnel) ; migration des points de diffusion SSE.
- **Livrables** : `backend/egen/events/` ; migration de la table d'événements si nécessaire.
- **Validation** : un flux SSE diffusé par `api` reçoit les événements produits par un `worker` distinct ; un `api` redémarré en cours de flux permet la reprise (`Last-Event-ID`).

### T3.3 — Sessions d'agents sans état local ; fin du repli silencieux
- **Dépend de** : T3.1
- **Objet** : (audit T1.3 : les agents de chat vivent dans le dictionnaire `active_sessions` du processus)  reconstruire l'agent à partir des points de sauvegarde à la demande ; appliquer ADR-017 (échec explicite sans checkpoint).
- **Livrables** : suppression ou verrouillage du repli vers un agent sans point de sauvegarde ; tests.
- **Validation** : une conversation continue après redémarrage de `api` et de `worker` ; l'indisponibilité du checkpoint produit une erreur claire et un événement `run.failed`.

### T3.4 — File de tâches durable
- **Dépend de** : T1.3, T3.1
- **Objet** : baux, battements de vie, reprise sur expiration, compteur de génération, lettres mortes, ordre et priorités, limites de tentatives.
- **Livrables** : migration `egen_` sur `background_tasks` (bail, battement de vie, génération, attente croissante, lettres mortes) ; réconciliation au démarrage des tâches orphelines ; documentation du comportement. Constat T1.3 : les colonnes 023 de `tasks` ne sont pas utilisées par le code ; on ne s'appuie pas dessus (ADR-006, ADR-018).
- **Validation** : arrêt brutal (`kill -9`) d'un travailleur en cours d'exécution → un autre reprend à l'expiration du bail depuis le dernier point de sauvegarde, sans doublon d'effet (avec outil idempotent) ; une tâche qui échoue N fois va en lettres mortes.

### T3.5 — Annulation et échéances
- **Dépend de** : T3.4
- **Objet** : propager l'annulation et les échéances jusqu'aux appels de modèle et d'outils.
- **Livrables** : gestion de `cancel_requested`, `deadline`.
- **Validation** : annulation d'une exécution longue en moins de X secondes (valeur fixée par la mesure) ; dépassement d'échéance → `timed_out`.

### T3.6 — Limitation de débit et quotas partagés
- **Dépend de** : T3.1
- **Objet** : (audit T1.6 : l'adresse du client est prise dans `X-Forwarded-For`, contrôlable par le client ; mémoire non bornée) liste de proxys de confiance configurable, jamais d'en-tête non fiable ;  remplacer la limitation par IP en mémoire par une limitation **partagée entre répliques**, avec une clé de limitation interchangeable (adresse IP par défaut ; jeton dès que l'identité est disponible, voir T4.3) ; quotas de concurrence par rôle.
- **Livrables** : implémentation sur PostgreSQL ou Redis ; réglages.
- **Validation** : la limite tient avec deux répliques `api` ; réponse `429` avec `Retry-After`.

### T3.7 — Planificateur et déclencheurs fiables
- **Dépend de** : T2.5
- **Objet** : (constat T2.5 : un échec de mise en file laisse un enregistrement d'exécution qui compte dans la limite de concurrence et bloque les planifications suivantes)  un seul planificateur actif (verrou consultatif), politique des exécutions manquées, fuseaux horaires, surveillance de fichiers confiée à un rôle.
- **Livrables** : verrou ; options ; tests.
- **Validation** : deux `scheduler` lancés → un seul déclenche ; arrêt puis relance → politique de rattrapage appliquée ; test de passage à l'heure d'été.

### T3.8 — Arrêt gracieux
- **Dépend de** : T3.4
- **Objet** : (audit T1.8 : l'arrêt attend la fin de la plus longue exécution, sans borne ; mesuré 29,1 s) délai de vidange **borné** puis remise en file des exécutions non terminées ;  à `SIGTERM`, cesser d'accepter, terminer ou rendre les tâches, fermer proprement ; `/readyz` passe à « non prêt ».
- **Livrables** : gestion des signaux par rôle.
- **Validation** : redémarrage progressif de la plateforme sans perte ni doublon d'exécution (test).

### T3.9 — Budgets, garde-fous et interrupteur général
- **Dépend de** : T3.4
- **Objet** : limites par exécution (jetons, coût, durée, étapes, profondeur de délégation, concurrence), détection de boucle, `EGEN_AGENTS_PAUSED`.
- **Livrables** : middleware ou garde dans le moteur ; événement `budget.exceeded` ; réglages par défaut et par agent.
- **Validation** : un agent volontairement en boucle est arrêté ; l'interrupteur empêche toute nouvelle exécution et laisse les exécutions en cours se terminer ou se mettre en pause selon réglage.

### T3.10 — Tests de résilience
- **Dépend de** : T3.2 à T3.9
- **Objet** : pannes simulées.
- **Livrables** : suite de tests et `docs/egen/rapports/resilience.md` : arrêt brutal de travailleur, redémarrage de base, coupure réseau vers le fournisseur de modèle, saturation de la file, disque plein.
- **Validation** : chaque scénario a un résultat attendu et constaté ; aucun scénario ne perd d'exécution silencieusement.

---

# PHASE P4 — Socle de sécurité

### T4.1 — Identité : port, jetons de service, OIDC
- **Dépend de** : T2.6, T2.8
- **Objet** : `IdentityPort` ; adaptateur jetons de service (création, hachage, portées, expiration, rotation, révocation) ; adaptateur OIDC/JWT (signature, émetteur, audience, expiration, liste d'algorithmes) ; adaptateur développement.
- **Livrables** : `backend/egen/identity/` ; table `egen_api_tokens` ; commandes de gestion.
- **Validation** : tests : jeton valide / expiré / révoqué / mauvaise audience / algorithme interdit / signature altérée ; le jeton n'apparaît jamais en clair en base ni dans les journaux.

### T4.2 — Démarrage sécurisé par défaut
- **Dépend de** : T4.1
- **Objet** : refuser de démarrer hors développement sans authentification valide ; CORS par configuration ; avertissement fort en mode développement sans authentification.
- **Livrables** : gardes de démarrage ; documentation.
- **Validation** : tests de démarrage pour chaque combinaison `ENVIRONMENT` × `EGEN_AUTH_MODE`.

### T4.3 — Authentification de toutes les routes
- **Dépend de** : T1.1, T4.1
- **Objet** : intergiciel global ; liste explicite des routes publiques (`/healthz`, `/readyz`, éventuellement `/metrics`) ; adaptation de l'interface web ; jeton comme clé de la limitation de débit en place (une seule réplique `api` tant que T3.1 et T3.6 ne sont pas faites).
- **Livrables** : intergiciel ; test de parcours de toutes les routes déclarées.
- **Validation** : le test échoue si une route non listée répond sans authentification ; l'interface fonctionne avec un jeton ; la limitation de débit en place utilise le jeton comme clé (limitation partagée entre répliques : T3.6).

### T4.4 — Portées techniques et `AuthorizationPort`
- **Dépend de** : T4.3
- **Objet** : port de décision, adaptateur par défaut (portées + classes de risque), application sur les routes et sur les outils.
- **Livrables** : `backend/egen/authorization/` ; décorateurs / dépendances ; table des portées par route.
- **Validation** : matrice automatisée route × portée ; décision et raison écrites au journal d'audit.

### T4.5 — Contexte d'acteur et `scope_ref`
- **Dépend de** : T4.4
- **Objet** : `ScopeResolver` ; propagation de `actor_id` et `scope_ref` dans exécutions, événements, audit, mémoire, fils, fichiers.
- **Livrables** : colonnes et migrations ; préfixage des espaces ; adaptateur par défaut (espace unique).
- **Validation** : test d'isolation : deux `scope_ref` distincts ne voient jamais les données l'un de l'autre (mémoire, fils, fichiers, exécutions).

### T4.6 — Classes de risque et approbations configurables
- **Dépend de** : T1.5, T4.4
- **Objet** : (audit T1.7 : les middlewares maison ne couvrent pas le chemin des agents profonds et celui de permissions par rôle est décoratif ; la décision et l'approbation s'appliquent **à l'exécution de l'outil**, commune aux deux chemins)  attribut de risque sur chaque outil ; politique par défaut : `destructive` exige l'approbation ; règle pour `write` ; généralisation de `MANDATORY_APPROVAL_TOOLS`.
- **Livrables** : registre de risques des outils natifs ; configuration ; branchement sur `interrupt_on`.
- **Validation** : un outil `destructive` ne s'exécute jamais sans approbation (test, y compris après reprise) ; changement de politique par configuration seulement.

### T4.7 — Contrôle de sortie réseau
- **Dépend de** : T1.5
- **Objet** : (audit T1.5 : `public_http` ne protège que `web_fetch` et `http_request` ; les gabarits d'outils, `generate_image`, MCP et les webhooks sortants appellent Internet sans contrôle ; la politique **remplace** `public_http` et couvre tous les appels sortants)  politique de destinations (hôtes, plages, ports), blocage des adresses privées par défaut, liste blanche interne explicite, épinglage DNS, redirections contrôlées ; application à `http_request`, `web_fetch`, client MCP HTTP, webhooks sortants, connecteurs.
- **Livrables** : `backend/egen/egress/` ; configuration `EGEN_EGRESS_*`.
- **Validation** : tests SSRF (IP privées, redirection vers interne, rebinding DNS, IPv6, notations d'adresse alternatives) refusés ; destination interne autorisée seulement si listée.

### T4.8 — Durcissement des outils fichiers et processus
- **Dépend de** : T1.5, T1.6
- **Objet** : **première tâche à traiter de la phase P4 avec T4.1 à T4.3** (audit T1.6 : M18 permet l'exécution de code à distance sans authentification, démontré sur l'`eval` ; M6 lecture libre du disque) ;  (audit T1.5 : `read_file`, `ls`, `glob`, `grep` ne sont pas confinés ; gabarits SQL vulnérables à l'injection ; `calculator` sans plafond d'exposant ; serveurs MCP lancés par `npx -y` sans version figée) confiner ces outils à l'espace de travail de l'acteur, remplacer la construction SQL par des paramètres liés avec un compte de base en lecture seule, plafonner `calculator` ;  remplacer les trois `eval` d'expressions de workflow (`executor.py` lignes 2876 et 2960, `codegen/langgraph.py` ligne 324 ; constat de T1.1, menace M18) par un évaluateur à liste blanche testé contre les évasions classiques ; confinement des fichiers (liens symboliques, chemins absolus) ; sous-processus MCP stdio et CLI : liste de commandes autorisées, environnement purgé (dont toutes les variables marquées secrètes au registre, ADR-025), pas d'interpréteur de commandes, limites de ressources ; désactivation par défaut du harnais Codex et des outils CLI en profil production.
- **Livrables** : garde-fous ; profils `development` et `production` des outils.
- **Validation** : tests d'évasion échouent ; en production, activer un outil à risque exige un réglage explicite journalisé.

### T4.9 — Secrets : rotation et non-fuite
- **Dépend de** : T2.7
- **Objet** : (audit T1.6 : clé par défaut publique tant que `ENVIRONMENT` est absent, sel fixe, une seule clé) sel par installation, refus de la clé par défaut hors développement explicite,  clés de chiffrement versionnées (re-chiffrement), filtre de masquage des journaux et événements, interdiction des secrets dans les invites.
- **Livrables** : service de chiffrement versionné ; commande de rotation ; filtre.
- **Validation** : rotation de clé sans perte de données (test) ; test de fuite : des secrets-témoins injectés n'apparaissent dans aucun journal, événement ni invite.

### T4.10 — Journal d'audit renforcé
- **Dépend de** : T4.5
- **Objet** : (audit T1.6 : le service d'audit existant n'est jamais appelé, la table reste vide) **appeler** les fonctions existantes aux endroits prévus, puis ajouter :  couverture complète, chaînage de hachages, commande de vérification, export externe (`AuditSinkPort`).
- **Livrables** : extension du service d'audit ; commande `egen-agent audit verify`.
- **Validation** : une ligne modifiée ou supprimée en base est détectée par la vérification ; tous les événements listés en §4.7 de [05-SECURITE.md](05-SECURITE.md) sont journalisés.

### T4.11 — Défense contre l'injection de consignes par le contenu des outils
- **Dépend de** : T4.6
- **Objet** : marquage de tout contenu d'outil comme non fiable dans l'invite, limites de taille, résultats structurés, règle : une action `write` ou `destructive` proposée juste après lecture de contenu non fiable exige l'approbation (réglable), jeux de cas d'attaque.
- **Livrables** : middleware ; jeu de tests d'attaque (`tests/security/injection/`).
- **Validation** : les cas d'attaque du jeu ne déclenchent aucune action privilégiée sans approbation ; résultats consignés, y compris les échecs connus.

### T4.12 — Webhooks entrants durcis
- **Dépend de** : T4.3
- **Objet** : (audit T1.6 : signature facultative par défaut, secret stocké en clair et renvoyé par l'API) signature **obligatoire** par défaut, secret jamais renvoyé après sa création ou sa régénération, stockage non lisible ;  secret par déclencheur, horodatage borné, cache anti-rejeu, taille limitée.
- **Livrables** : modifications des routes de webhooks.
- **Validation** : rejeu refusé ; horodatage ancien refusé ; corps trop gros refusé ; secret d'un autre déclencheur refusé.

### T4.13 — En-têtes, transport, tailles
- **Dépend de** : T4.3
- **Objet** : en-têtes de sécurité, guide TLS au proxy, limites de taille et de durée, validation des fichiers téléversés.
- **Livrables** : intergiciel ; exemples de proxy dans `deploy/`.
- **Validation** : analyse automatique des en-têtes sans alerte majeure ; téléversements hors limites refusés.

### T4.14 — Modèle de menaces final et tests de sécurité automatisés
- **Dépend de** : T4.1 à T4.13
- **Objet** : finaliser [05-SECURITE.md](05-SECURITE.md) ; intégrer SAST et audits de dépendances en CI ; regrouper les tests de sécurité.
- **Livrables** : suite `tests/security/` ; étape CI ; rapport.
- **Validation** : M1 à M21 ont chacune un contrôle testé ou une exception documentée et acceptée.

---

# PHASE P5 — Interfaces externes

### T5.1 — Spécification OpenAPI `/v1`
- **Dépend de** : T1.10, T4.4
- **Objet** : écrire la spécification **avant** le code : ressources, schémas, erreurs, pagination, idempotence, versionnement, portées.
- **Livrables** : `docs/egen/api/openapi-v1.yaml` ; revue.
- **Validation** : la spécification est valide (outil de validation) ; chaque ressource de [03-INTERFACES-EXTERNES.md](03-INTERFACES-EXTERNES.md) y figure.

### T5.2 — Exécutions `/v1/runs`
- **Dépend de** : T5.1, T3.4, T4.5
- **Objet** : création asynchrone, lecture, liste, annulation, sur le moteur existant (workflows et agents).
- **Livrables** : `backend/egen/gateway/runs.py` ; migrations.
- **Validation** : exécution d'un agent et d'un workflow via `/v1`, états et résultats conformes à la spécification ; tests de contrat.

### T5.3 — Idempotence
- **Dépend de** : T5.2
- **Objet** : table des clés, rejeu de la réponse, conflit.
- **Livrables** : implémentation et nettoyage périodique.
- **Validation** : deux requêtes identiques → une seule exécution ; même clé avec contenu différent → `409`.

### T5.4 — Flux d'événements reprenable
- **Dépend de** : T3.2, T5.2
- **Objet** : SSE avec identifiants croissants, `Last-Event-ID`, interrogation par `?after=`, battements, rétention.
- **Livrables** : route de flux ; stockage d'événements.
- **Validation** : coupure réseau au milieu → reprise sans perte ni doublon ; un client sans SSE suit par interrogation.

### T5.5 — Approbations
- **Dépend de** : T4.6, T5.2
- **Objet** : table `egen_approvals`, liste, décision `approve` / `reject` / `edit`, expiration, reprise de l'exécution.
- **Livrables** : routes `/v1/approvals` ; événements.
- **Validation** : exécution mise en attente, approuvée par un autre acteur, reprise exactement une fois ; décision tardive après expiration refusée ; approbations concurrentes : la première gagne.

### T5.6 — Agents et workflows comme ressources
- **Dépend de** : T1.3, T5.1
- **Objet** : CRUD, import, export (JSON) et validation des agents et workflows **tels que stockés aujourd'hui** ; le schéma « en code » versionné et les commandes `plan` / `apply` sont ajoutés ensuite par T7.2 sur ces mêmes routes.
- **Livrables** : routes `/v1/agents`, `/v1/workflows`.
- **Validation** : aller-retour export → import identique ; refus d'une définition invalide avec message précis.

### T5.7 — Webhooks sortants et outbox
- **Dépend de** : T3.2, T4.7
- **Objet** : abonnements, signature horodatée, tentatives avec attente croissante, lettres mortes, journal, rejeu.
- **Livrables** : rôle `delivery` ; `backend/egen/delivery/` ; routes d'abonnement.
- **Validation** : livraison après panne du destinataire ; signature vérifiable par un exemple de récepteur fourni ; aucune perte si le processus s'arrête entre la transaction et l'envoi.

### T5.8 — Enveloppe CloudEvents et catalogue d'événements
- **Dépend de** : T5.7
- **Objet** : figer le format et les types d'événements.
- **Livrables** : `docs/egen/api/evenements.md` ; schémas JSON des `data`.
- **Validation** : chaque événement émis valide son schéma (test automatique).

### T5.9 — Adaptateurs de bus externes (entrée et sortie)
- **Dépend de** : T5.8
- **Objet** : `EventSinkPort` / `EventSourcePort` ; premier adaptateur Redis Streams ; déclencheur « message de bus → exécution ».
- **Livrables** : adaptateurs ; documentation d'écriture d'un adaptateur supplémentaire.
- **Validation** : publication des événements vers Redis ; message entrant → exécution lancée ; reprise après redémarrage sans perte.

### T5.10 — Serveur MCP
- **Dépend de** : T5.2, T4.4
- **Objet** : exposer agents et workflows autorisés comme outils MCP en HTTP avec authentification (évaluer `fastapi-mcp`).
- **Livrables** : endpoint MCP ; documentation.
- **Validation** : un client MCP de test découvre et appelle un agent ; l'appel respecte authentification et portées.

### T5.11 — Client MCP HTTP et sessions fiables
- **Dépend de** : T4.7, T1.5
- **Objet** : transport HTTP, en-têtes d'authentification, TLS, délais, annulation, concurrence, rafraîchissement de la découverte.
- **Livrables** : `backend/egen/tools/mcp_http.py` ; intégration au gestionnaire.
- **Validation** : serveur MCP de test : appels concurrents, délai dépassé, serveur arrêté en cours d'appel, schéma modifié ; comportements attendus et journalisés.

### T5.12 — Import d'outils depuis OpenAPI
- **Dépend de** : T4.6, T5.11
- **Objet** : générer les outils et leurs classes de risque à partir d'une spécification.
- **Livrables** : importeur ; commande `egen-agent tools import`.
- **Validation** : import d'une spécification réelle ; `GET` → `read`, `DELETE` → `destructive` ; surcharge possible.

### T5.13 — Ligne de commande
- **Dépend de** : T5.2, T5.5
- **Objet** : `egen-agent` (commandes de [03-INTERFACES-EXTERNES.md](03-INTERFACES-EXTERNES.md) §8).
- **Livrables** : paquet CLI ; aide ; complétion.
- **Validation** : chaque commande a un test ; installation par une seule commande.

### T5.14 — SDK Python et TypeScript
- **Dépend de** : T5.1
- **Objet** : générer depuis OpenAPI, compléter d'exemples.
- **Livrables** : `sdk/python/`, `sdk/typescript/` ; publication interne.
- **Validation** : exemple de bout en bout dans chaque langage contre une instance de test.

### T5.15 — Évaluation : endpoint compatible OpenAI et protocole agent-à-agent
- **Dépend de** : T5.2
- **Objet** : établir par écrit si un besoin réel existe ; si oui, implémenter une façade mince, sinon consigner la décision.
- **Livrables** : note de décision dans [06-DECISIONS-ARCHITECTURE.md](06-DECISIONS-ARCHITECTURE.md) ; code éventuel.
- **Validation** : décision écrite ; si implémenté, tests de compatibilité avec un client courant.

### T5.16 — Tests de contrat et politique de version
- **Dépend de** : T5.2 à T5.14
- **Objet** : tests générés depuis OpenAPI, détection de rupture, politique de dépréciation.
- **Livrables** : étape CI de comparaison de spécifications ; `docs/egen/api/politique-version.md`.
- **Validation** : une modification cassante de `/v1` fait échouer la CI.

---

# PHASE P6 — Contrat de connecteur côté agent

### T6.1 — Spécification du contrat de connecteur
- **Dépend de** : T1.5, T5.1
- **Objet** : manifeste, enveloppe d'appel, réponse normalisée, erreurs, idempotence, simulation, échéance, santé, authentification, pagination, limites.
- **Livrables** : `docs/egen/connecteurs/contrat-v1.md` et schémas JSON du manifeste.
- **Validation** : revue ; les exemples du manifeste valident le schéma.

### T6.2 — Registre de connecteurs
- **Dépend de** : T6.1, T4.4
- **Objet** : table `egen_connectors`, API d'enregistrement, versions, activation et désactivation, état de santé, références de secrets.
- **Livrables** : modèle, routes `/v1/connectors`, interface minimale en CLI.
- **Validation** : enregistrement, désactivation (les agents perdent l'outil), changement de version.

### T6.3 — Enveloppe d'appel standard
- **Dépend de** : T6.1, T5.11
- **Objet** : ajouter automatiquement trace, clé d'idempotence, identifiant d'exécution, acteur, portée, simulation, échéance ; normaliser les réponses ; transformer les erreurs en messages utiles pour l'agent.
- **Livrables** : couche d'appel d'outil.
- **Validation** : un connecteur de test reçoit tous les en-têtes ; un outil non idempotent n'est jamais rejoué.

### T6.4 — Résilience par connecteur
- **Dépend de** : T6.3
- **Objet** : délais, relances limitées aux cas sûrs, attente avec dispersion, disjoncteur, cloison de concurrence.
- **Livrables** : paramètres par connecteur et par outil.
- **Validation** : connecteur en panne → disjoncteur ouvert, l'agent reçoit une erreur claire, reprise automatique à la guérison.

### T6.5 — Mode simulation (dry-run)
- **Dépend de** : T6.3
- **Objet** : appels en simulation pour les outils qui la déclarent ; les autres sont bloqués ou simulés selon réglage.
- **Livrables** : option d'exécution `dry_run` bout en bout.
- **Validation** : une exécution en simulation ne produit aucun effet sur un connecteur de test et le démontre.

### T6.6 — Connecteur de référence et kit de conformité
- **Dépend de** : T6.3 à T6.5
- **Objet** : un connecteur d'exemple et la commande `connector verify`.
- **Livrables** : `examples/connector-reference/` ; kit de tests.
- **Validation** : le connecteur de référence passe ; un connecteur volontairement défectueux échoue sur chaque règle violée.

### T6.7 — Santé et découverte
- **Dépend de** : T6.2
- **Objet** : vérification périodique, rafraîchissement des capacités, événement `connector.health_changed`, signaux de dépréciation.
- **Livrables** : tâche périodique ; métriques.
- **Validation** : arrêt d'un connecteur → état dégradé en moins de la période configurée et événement émis.

### T6.8 — Guide du développeur de connecteurs
- **Dépend de** : T6.6
- **Objet** : documentation et exemples dans au moins deux langages représentatifs de l'écosystème (Python/Django, Java/Quarkus).
- **Livrables** : `docs/egen/connecteurs/guide.md` ; deux exemples exécutables.
- **Validation** : les deux exemples passent le kit de conformité.

---

# PHASE P7 — Moteur agentique : consolidation et définitions en code

### T7.1 — Moteur par défaut et capacités
- **Dépend de** : T1.3, T3.3
- **Objet** : appliquer ADR-003 ; tests de capacités par moteur ; désactivation des moteurs hébergés hors ligne.
- **Livrables** : indicateurs de capacité vérifiés ; tests.
- **Validation** : en mode hors ligne, un agent configuré pour un moteur hébergé est refusé avec un message clair.

### T7.2 — Définitions d'agents et de workflows en code
- **Dépend de** : T1.3, T5.6
- **Objet** : schéma versionné, validateur, commandes `plan` / `apply` / `export`, idempotence, détection de dérive.
- **Livrables** : `backend/egen/definitions/` ; `docs/egen/agents/schema-v1.md` ; exemples.
- **Validation** : `apply` répété ne change rien ; `plan` affiche exactement la différence ; l'export d'un agent de l'éditeur visuel puis son `apply` donne un agent équivalent.

### T7.3 — Passerelle de modèles
- **Dépend de** : T1.3, T2.12
- **Objet** : abstraction des fournisseurs, chaîne de repli, délais, relances, budgets par exécution, normalisation de l'usage, serveurs locaux de première classe, catalogue configurable par fichier.
- **Livrables** : `ModelProviderPort` ; catalogue ; documentation.
- **Validation** : repli automatique quand le fournisseur principal tombe (test) ; un modèle local fonctionne sans Internet ; l'usage est normalisé entre fournisseurs.

### T7.4 — Mémoire et isolation
- **Dépend de** : T4.5, T1.4
- **Objet** : (audit T1.4 et T1.5 : quatre mécanismes de mémoire ; `memory_store` ne stocke rien et `memory_recall` n'est pas implémenté, à brancher ou retirer)  espaces par `scope_ref`, politiques de rétention, purge, vérification des magasins de mémoire.
- **Livrables** : API de purge ; réglages de rétention.
- **Validation** : tests d'isolation de la mémoire longue ; purge effective et journalisée.

### T7.5 — Connaissance (RAG) : une chaîne unique derrière un port
- **Dépend de** : T1.4, T4.5
- **Objet** : audit T1.4 : la recherche RAG est inopérante dans la base (statut de projet jamais `ready`, session synchrone utilisée dans un contexte asynchrone, deux chaînes d'indexation disjointes, modèle d'embeddings codé en dur et en ligne si une clé existe). Définir `KnowledgeRetrieverPort` (pgvector par défaut, adaptateur de registre externe) ; **fusionner** les deux chaînes en une seule (documents téléversés et fichiers de l'espace de travail) avec `project_id` et `scope_ref` filtrables ; corriger l'accès asynchrone ; rendre le modèle d'embeddings **configurable** (le réglage `EMBEDDING_MODEL` devient effectif), local par défaut, et enregistrer modèle, version et dimension avec les vecteurs ; détecter une incompatibilité et fournir un outil de ré-indexation ; faire respecter `CHUNK_SIZE` et `CHUNK_OVERLAP`.
- **Livrables** : port, adaptateurs, migration `egen_`, commande de ré-indexation, jeu de questions de référence (`tests/evals/`).
- **Validation** : un document téléversé est retrouvé par la recherche et par le chat, **sans aucune simulation de la couche de session dans les tests** ; deux espaces (`scope_ref`) ne se voient pas ; le changement de modèle d'embeddings est détecté puis la ré-indexation complète réussit ; en mode hors ligne aucun appel d'embeddings ne sort ; pertinence mesurée sur le jeu de référence avec le vrai modèle local (valeur initiale consignée).

### T7.6 — Superviseur et essaim durcis
- **Dépend de** : T3.9
- **Objet** : (audit T1.3 : porte sur `official_patterns.py` et l'outil `task`, seuls en service ; `supervisor.py` et `swarm.py` sont du code mort)  profondeur et parallélisme maximum, détection de boucle de délégation, politique d'échec d'un sous-agent.
- **Livrables** : limites configurables ; tests avec modèles factices.
- **Validation** : une délégation circulaire est interrompue ; l'échec d'un sous-agent suit la politique choisie.

### T7.7 — Sous-agents dynamiques sûrs
- **Dépend de** : T4.8, T7.6
- **Objet** : interpréteur QuickJS : désactivé par défaut en production, approbation d'évaluation, limites de temps et de mémoire, liste d'outils autorisés.
- **Livrables** : profils ; tests.
- **Validation** : code de sous-agent qui boucle ou consomme trop est arrêté ; outil hors liste refusé.

### T7.8 — Approbation humaine robuste
- **Dépend de** : T5.5
- **Objet** : persistance, expiration, concurrence, correction de la reprise, audit ; sortie du statut « expérimental ».
- **Livrables** : tests de reprise après redémarrage ; mise à jour de la documentation amont si nécessaire.
- **Validation** : arrêt complet de la plateforme pendant l'attente d'une approbation, redémarrage, approbation, reprise correcte.

### T7.9 — Banc d'évaluation
- **Dépend de** : T7.2, T7.3
- **Objet** : exécuter des scénarios d'agents avec fournisseurs factices (déterministes) et, en option, un modèle local ; comparer les versions.
- **Livrables** : `tests/evals/` ; rapports comparatifs ; étape CI.
- **Validation** : un changement de consigne ou d'outil qui dégrade un scénario fait échouer l'étape.

### T7.10 — Bibliothèque d'agents de référence
- **Dépend de** : T7.2, T1.10
- **Objet** : conserver les modèles d'agents utiles de l'amont après audit, retirer ceux sans rapport, ajouter quelques agents de référence **génériques** (aucun métier).
- **Livrables** : définitions en code, documentées.
- **Validation** : chaque agent de référence passe le banc d'évaluation.

---

# PHASE P8 — Observabilité et exploitation

### T8.1 — Journaux structurés
- **Dépend de** : T2.6
- **Objet** : (audit T1.7 : `LoggingMiddleware` écrit par défaut des extraits de conversations)  JSON, corrélation (`request_id`, `run_id`, `trace_id`, `actor_id`), masquage.
- **Livrables** : configuration de journalisation ; documentation des champs.
- **Validation** : tout événement d'une exécution se retrouve par `run_id` ; test de non-fuite de secrets (T4.9).

### T8.2 — Traces OpenTelemetry
- **Dépend de** : T8.1
- **Objet** : requête → file → travailleur → étapes d'agent → appels d'outils → base.
- **Livrables** : instrumentation ; export configurable ; `traceparent` propagé aux connecteurs.
- **Validation** : une trace unique relie une requête `/v1/runs` à l'appel d'un connecteur de test.

### T8.3 — Métriques Prometheus
- **Dépend de** : T3.4, T5.7
- **Objet** : `/metrics` au format standard : exécutions par état, durées, jetons, coûts, profondeur de file, approbations en attente, retard de l'outbox, erreurs par connecteur.
- **Livrables** : métriques et documentation.
- **Validation** : exposition valide (outil de contrôle) ; chaque métrique évolue lors d'un scénario de test.

### T8.4 — Sondes de santé
- **Dépend de** : T2.8
- **Objet** : (audit T1.8 : l'amont répond 200 même base arrêtée, le contrôle des travailleurs plante, le contrôle des points de sauvegarde ment) codes HTTP significatifs (503 si non prêt), composants réparés ;  `/healthz`, `/readyz` (base, schéma à jour, checkpoints, file, bus).
- **Livrables** : routes publiques.
- **Validation** : chaque dépendance coupée fait passer `/readyz` à « non prêt » avec la cause.

### T8.5 — Traçage d'appels de modèles (Langfuse) en option
- **Dépend de** : T1.8
- **Objet** : vérifier la compatibilité du chemin d'import avec la version installée, corriger, rendre optionnel.
- **Livrables** : correctif ou désactivation documentée.
- **Validation** : avec Langfuse configuré, des appels de modèle apparaissent ; sans, aucun avertissement parasite.

### T8.6 — Tableaux de bord et alertes
- **Dépend de** : T8.3
- **Objet** : tableaux Grafana et règles d'alerte listées en §11 de [04-DEPLOIEMENT-ET-EXPLOITATION.md](04-DEPLOIEMENT-ET-EXPLOITATION.md).
- **Livrables** : `deploy/observability/`.
- **Validation** : profil `observability` lance l'ensemble ; chaque alerte se déclenche lors d'un scénario de panne simulée.

### T8.7 — Suivi des coûts et des jetons
- **Dépend de** : T7.3
- **Objet** : coût par exécution, acteur, agent, modèle ; export ; alertes de budget.
- **Livrables** : unification avec le service de suivi existant ; routes de lecture.
- **Validation** : coût calculé conforme aux usages relevés sur un jeu de test ; coût inconnu distingué de zéro.

### T8.8 — Rétention et nettoyage
- **Dépend de** : T5.4, T5.7, T4.10
- **Objet** : politiques et tâches de nettoyage : historique d'exécutions, événements, outbox, audit (en respectant le chaînage), artefacts.
- **Livrables** : réglages, tâches périodiques, documentation.
- **Validation** : nettoyage effectif sans casser la vérification de la chaîne d'audit (archivage préalable).

### T8.9 — Runbooks et objectifs de service
- **Dépend de** : T8.6
- **Objet** : rédiger les runbooks de §14 de [04-DEPLOIEMENT-ET-EXPLOITATION.md](04-DEPLOIEMENT-ET-EXPLOITATION.md) ; définir des objectifs de service mesurables.
- **Livrables** : `docs/egen/operations/runbooks/` ; `docs/egen/operations/objectifs-service.md`.
- **Validation** : chaque runbook est exécuté une fois sur un incident simulé par une personne autre que l'auteur.

---

# PHASE P9 — Interface d'administration et identité du produit

### T9.1 — Client d'API unifié et authentifié
- **Dépend de** : T4.3, T5.2
- **Objet** : couche cliente unique pour l'interface (audit T1.2 : migrer les 14 fichiers qui appellent `fetch` directement et les 2 usages d'`EventSource`, qui ne peuvent pas envoyer d'en-tête, vers un lecteur de flux `fetch`, ADR-023) ; migration progressive vers `/v1` pour les fonctions d'exploitation ; gestion des erreurs et de l'authentification.
- **Livrables** : `src/egen/api/` ; adaptation de `src/lib/api-client.ts` (modification amont notée).
- **Validation** : l'interface fonctionne avec authentification activée ; les erreurs `401` / `403` aboutissent à un écran compréhensible.

### T9.2 — Connexion et gestion des jetons de service
- **Dépend de** : T9.1, T4.1
- **Objet** : écran d'accès (jeton ou OIDC), création, rotation, révocation de jetons.
- **Livrables** : pages.
- **Validation** : parcours complet testé en navigateur.

### T9.3 — Écrans d'exploitation
- **Dépend de** : T9.1, T5.4, T5.5
- **Objet** : liste et détail des exécutions avec flux d'événements, file d'approbations, santé, outbox et webhooks.
- **Livrables** : pages.
- **Validation** : un scénario de test d'approbation se déroule entièrement depuis l'interface.

### T9.4 — Écrans de connecteurs
- **Dépend de** : T6.2, T6.7, T9.1
- **Objet** : registre, santé, test d'appel, simulation.
- **Livrables** : pages.
- **Validation** : enregistrement et test d'un connecteur de référence depuis l'interface.

### T9.5 — Écrans d'agents en code
- **Dépend de** : T7.2, T9.1
- **Objet** : import, export, différence, historique de versions.
- **Livrables** : pages.
- **Validation** : modification dans l'éditeur → export → différence visible.

### T9.6 — Identité du produit
- **Dépend de** : T0.2
- **Objet** : nom EGEN Agent Studio, logo, thème, titres, page « À propos » avec attribution à LangConfig et licence.
- **Livrables** : ressources graphiques libres de droits ou fournies par le responsable ; page.
- **Validation** : aucune mention résiduelle trompeuse ; attribution et licence accessibles dans l'interface.

### T9.7 — Internationalisation
- **Dépend de** : T9.1
- **Objet** : français par défaut, anglais ; extraction des textes.
- **Livrables** : fichiers de traduction ; sélecteur de langue.
- **Validation** : aucun texte en dur dans les écrans ajoutés ; bascule de langue testée.

### T9.8 — Traitement des modules expérimentaux
- **Dépend de** : T1.9, T1.11
- **Objet** : (audit T1.9 : le code mort, la coque Tauri, la page Community et les dépendances inutiles sont retirés par T1.11 ; il reste à traiter) présentations, OAuth Google et vue 3D : fermer par défaut puis supprimer sauf besoin exprimé ; appliquer les décisions de l'audit : désactivation par option puis, selon décision, suppression.
- **Livrables** : options, suppressions, mise à jour de la documentation et de la liste des modifications amont.
- **Validation** : en profil de production, aucun module expérimental n'est joignable ; la construction et les tests passent.

### T9.9 — Accessibilité, adaptation aux écrans, performance
- **Dépend de** : T9.3
- **Objet** : clavier, contrastes, mobiles, chargement différé des modules lourds (3D).
- **Livrables** : corrections ; budget de performance.
- **Validation** : contrôle automatisé d'accessibilité sans erreur bloquante sur les écrans ajoutés ; budget respecté.

---

# PHASE P10 — Qualité, documentation, recette, version 1.0

### T10.1 — Stratégie de tests
- **Dépend de** : T0.5
- **Objet** : pyramide de tests, objectifs de couverture mesurés à partir de la base de référence, conventions.
- **Livrables** : `docs/egen/qualite/strategie-tests.md`.
- **Validation** : objectifs chiffrés et suivis en CI.

### T10.2 — Tests d'intégration en conteneurs
- **Dépend de** : T2.4, T5.9, T6.6
- **Objet** : (reprendre `scripts/egen/check_roles.py`, qui prouve les rôles de processus avec de vrais processus)  scénarios complets sur la plateforme déployée : exécution, approbation, webhook sortant, bus, connecteur de référence, MCP.
- **Livrables** : suite et étape CI.
- **Validation** : l'étape passe sur `main`.

### T10.3 — Tests de bout en bout navigateur
- **Dépend de** : T9.3 à T9.5
- **Objet** : parcours d'administration automatisés.
- **Livrables** : suite Playwright.
- **Validation** : l'étape passe sur `main`.

### T10.4 — Tests de charge
- **Dépend de** : T3.10, T8.3
- **Objet** : mesurer exécutions simultanées, débit de l'API, latence d'événements, taille de file supportée, comportement sous saturation.
- **Livrables** : scripts ; `docs/egen/rapports/charge.md` ; ajustement de la section 13 de [04-DEPLOIEMENT-ET-EXPLOITATION.md](04-DEPLOIEMENT-ET-EXPLOITATION.md) avec les chiffres mesurés.
- **Validation** : chaque chiffre publié est reproductible avec les scripts fournis.

### T10.5 — Revue de sécurité interne
- **Dépend de** : T4.14
- **Objet** : liste de contrôle d'intrusion interne, tentatives manuelles sur les menaces M1 à M21.
- **Livrables** : `docs/egen/rapports/revue-securite.md` ; `SECURITY.md`.
- **Validation** : aucun point critique ou élevé ouvert.

### T10.6 — Exercice de reprise après sinistre
- **Dépend de** : T2.9, T2.14
- **Objet** : restaurer la plateforme complète depuis les seules sauvegardes sur une machine vierge ; mesurer RPO et RTO.
- **Livrables** : `docs/egen/rapports/sinistre.md`.
- **Validation** : exécutions, agents, connecteurs et approbations restaurés et fonctionnels ; mesures consignées.

### T10.7 — Documentation complète
- **Dépend de** : toutes les phases précédentes
- **Objet** : guide de l'opérateur, guide du concepteur d'agents, guide du développeur de connecteurs, référence API, documentation des ports, ADR à jour ; contrôle automatique des liens.
- **Livrables** : `docs/egen/` finalisé ; `SECURITY.md` ; `README` racine renvoyant vers le dossier.
- **Validation** : une personne extérieure au code réalise installation, création d'un agent, enregistrement d'un connecteur et approbation en suivant uniquement la documentation.

### T10.8 — Revue finale des licences et conformité
- **Dépend de** : T0.6, T0.7
- **Objet** : actualiser l'inventaire, `NOTICE`, SBOM ; vérifier les ressources graphiques ajoutées.
- **Livrables** : documents à jour.
- **Validation** : aucune licence incompatible ou inconnue non traitée.

### T10.9 — Recette
- **Dépend de** : T10.1 à T10.8
- **Objet** : dérouler la liste de critères de réussite de §12 de [00-DOCUMENT-DE-PROJET.md](00-DOCUMENT-DE-PROJET.md) et la signer.
- **Livrables** : `docs/egen/rapports/recette-1.0.md`.
- **Validation** : tous les critères sont cochés avec leur preuve (rapport, test, lien).

### T10.10 — Version 1.0.0
- **Dépend de** : T10.9
- **Objet** : étiquette, images signées, notes de version, plan de maintenance, calendrier de synchronisation amont.
- **Livrables** : version publiée.
- **Validation** : installation de la 1.0.0 depuis les artefacts publiés sur un environnement vierge ; dossier de maintenance en place.

---

## Annexe — Vue d'ensemble des dépendances entre phases

```
P0 ─► P1 ─► P2 ─► P3 ─► P4 ─► P5 ─► P6 ─► P7 ─► P8 ─► P9 ─► P10
            │     ▲     ▲     ▲           ▲
            └─────┴─────┴─────┴───────────┘
   (P2 fournit les rôles et la configuration ; P4 dépend de P2 ;
    P5 dépend de P3 et P4 ; P7 dépend de P3, P4, P5 ; P8 peut démarrer
    dès P3 pour les journaux et la santé ; P9 dépend de P4, P5, P6, P7)
```

Parallélisme autorisé : T0.6 ∥ T0.7 ; T1.1 ∥ T1.2 ∥ T1.4 ; T2.2 ∥ T2.3 ; T4.7 ∥ T4.8 ∥ T4.12 ; T5.13 ∥ T5.14 ; T8.1 ∥ T8.4 dès que leurs dépendances sont satisfaites.
