# Décisions d'architecture (ADR)

| | |
|---|---|
| **Statut** | Registre vivant — révision 1 |
| **Date** | 18 décembre 2026 |
| **Règle** | Une décision a un numéro, un statut (**Acceptée**, **À confirmer**, **Remplacée**), un contexte, la décision, ses raisons et ses conséquences. Une décision « à confirmer » est une **recommandation retenue par défaut** : on avance avec elle, et on ne la change que si la tâche de vérification indiquée la contredit. |

---

## ADR-001 — Séparation en trois couches
**Statut :** Acceptée (exigence du responsable du projet)
**Décision :** La couche A (agents) est ce dépôt. La couche B (connecteurs) et la couche C (métier : politiques, tenants…) sont des projets séparés.
**Raisons :** Chaque couche évolue à son rythme ; la couche A doit rester utilisable seule.
**Conséquences :** Aucune règle métier dans ce dépôt ; la couche A publie des **ports** (points d'extension) et un **contrat de connecteur**.

## ADR-002 — Stratégie de fork
**Statut :** Acceptée
**Décision :** Conserver l'historique Git de LangConfig. Figer la base au commit `eb786cf` (étiquette `upstream-eb786cf`). Garder le dépôt amont comme remote `upstream`. Ne pas suivre `main` amont automatiquement : reprendre les correctifs **par thème** (cherry-pick) selon une cadence mensuelle et immédiatement pour les correctifs de sécurité.
**Raisons :** L'amont n'a pas de version publiée et évolue vite (React Flow 12, exécution durable, etc.).
**Conséquences :** Tout le nouveau code va dans des dossiers dédiés (`backend/egen/`, `src/egen/`, `deploy/`, `docs/egen/`). Les modifications de fichiers amont sont listées (T0.9).

## ADR-003 — Moteur d'exécution par défaut
**Statut :** Acceptée
**Décision :** Le moteur LangGraph + Deep Agents reste le moteur par défaut. L'abstraction `AgentRuntime` reste le point d'extension. **Aucun nouveau moteur n'est écrit pour la 1.0.** Les moteurs « Google ADK » et « Anthropic Managed Agents » restent disponibles mais **désactivés** quand `EGEN_OFFLINE_MODE=true`, car ils dépendent de services hébergés.
**Raisons :** Autonomie d'infrastructure ; le moteur actuel couvre les besoins.
**Conséquences :** Tests de capacités par moteur (T7.1).

## ADR-004 — Cible de déploiement
**Statut :** Acceptée
**Décision :** Docker Compose sur un serveur est la cible **principale** (support complet, documentation, tests). Kubernetes est la cible **secondaire** (chart fourni, support moindre en 1.0).
**Raisons :** Contextes d'intranet et d'administrations, souvent sans plateforme d'orchestration ; Compose est le plus simple à rendre reproductible et à tester hors ligne.

## ADR-005 — Bus d'événements interne
**Statut :** Acceptée
**Décision :** Par défaut, PostgreSQL : table **outbox** pour la fiabilité et `LISTEN/NOTIFY` pour la diffusion immédiate (les notifications ne portent que des identifiants, pas les données, car leur taille est limitée). Redis est un adaptateur **optionnel**. Le bus en mémoire actuel reste réservé aux tests et au mode `all`.
**Raisons :** Zéro composant supplémentaire ; transactionnel avec les données ; suffisant pour les volumes attendus.
**Conséquences :** T3.2 remplace le bus en mémoire derrière une interface.

## ADR-006 — File de travail
**Statut :** Acceptée
**Décision :** Conserver la file PostgreSQL `background_tasks` (`SKIP LOCKED`, registre de gestionnaires, travailleurs) et la compléter par une migration `egen_` : bail, battement de vie, génération, reprise sur expiration, attente croissante entre tentatives, lettres mortes (T3.4). Les exécutions `/v1` passent par cette file (gestionnaire `egen_run`).
**Raisons :** La file existe et fonctionne pour le claim concurrent ; ses défauts (aucune reprise après panne, reprises immédiates) sont constatés en T1.3 et se corrigent sur place ; évite d'introduire un courtier de messages. Le schéma 023 de la table `tasks` n'est pas utilisé par le code et n'est pas pris comme base.

## ADR-007 — Authentification de l'API
**Statut :** Acceptée
**Décision :** Deux modes combinables : **jetons de service** (créés et gérés par la plateforme, stockés hachés) et **jetons OIDC** (vérification seule via clés publiques). La plateforme ne gère ni comptes d'utilisateurs ni mots de passe.
**Raisons :** Autonomie (les jetons de service fonctionnent seuls) et compatibilité avec un fournisseur d'identité (Keycloak ou autre) fourni par la couche C ou l'organisation.
**Conséquences :** Port `IdentityPort` ; mode `none` strictement limité au développement (T4.1, T4.2).

## ADR-008 — Frontière avec les couches politique et tenant
**Statut :** Acceptée
**Décision :** La couche A définit `AuthorizationPort` (autoriser / refuser / exiger une approbation) et `ScopeResolver` (valeur opaque `scope_ref`). Les adaptateurs par défaut sont simples : portées techniques et espace unique. La couche C fournit ses propres adaptateurs.
**Raisons :** Évite de reconstruire la couche C dans la couche A, tout en gardant la plateforme sûre seule.

## ADR-009 — Interfaces externes : ordre et formats
**Statut :** Acceptée
**Décision :**
1. API REST `/v1` (OpenAPI 3.1), flux SSE reprenable, webhooks sortants signés, événements au format CloudEvents.
2. MCP : client HTTP et serveur MCP.
3. Bus externe : premier adaptateur **Redis Streams** (composant déjà optionnel), les autres (Kafka, NATS, AMQP) sur besoin documenté.
4. CLI et SDK Python / TypeScript générés.
5. Endpoint compatible OpenAI et protocole agent-à-agent : **évalués** (T5.15), implémentés seulement si un besoin réel est établi.
**Raisons :** Couvre les usages connus avec le minimum de composants.
**Conséquences :** `/api` (interne, UI) est conservée ; `/v1` est la seule API publique stable.

## ADR-010 — Définitions d'agents en code
**Statut :** Acceptée
**Décision :** Les agents et workflows se décrivent dans des fichiers versionnés ; une commande `plan` / `apply` les synchronise avec la base. L'éditeur visuel reste disponible et peut **exporter** vers ces fichiers.
**Raisons :** Reproductibilité du déploiement, revue de code, retour arrière.

## ADR-011 — Fonctions expérimentales de l'amont
**Statut :** Acceptée (précisée par T1.9)
**Décision :** Trois traitements, selon l'audit (`docs/egen/audit/experimental.md`) :
- **Supprimer** (tâche T1.11) : tout le code **inatteignable** et non testé (environ 19 750 lignes), la coque Tauri, la page « Community », les écrans de mémoire inatteignables, les dépendances inutilisées, les définitions de serveurs MCP intégrés qui pointent vers des paquets inexistants. Exceptions conservées : le service d'audit (base de T4.10) et trois composants d'interface à réemployer.
- **Fermer par défaut** (option de configuration, code conservé) : harnais Codex, présentations, OAuth Google, vue 3D. Les présentations et OAuth Google sont ensuite supprimés sauf besoin exprimé (T9.8).
- **Conserver, fermé par défaut** : Hermes et le cerveau de plateforme (le patron « brouillon puis approbation » est utile), à rouvrir derrière l'authentification en phase P7. Aujourd'hui ils n'acceptent que la boucle locale, donc ne fonctionnent pas derrière un proxy.
**Raisons :** réduire la surface d'attaque et le coût de lecture sans désorganiser les synchronisations avec l'amont : on supprime ce qui n'est référencé nulle part (pas de conflit possible avec une évolution amont qui l'utiliserait), on ferme le reste.
**Conséquences :** une vérification outillée (`scripts/egen/find_dead_code.py`) peut être relancée à chaque synchronisation avec l'amont.

## ADR-012 — Identité du produit et nommage
**Statut :** Acceptée
**Décision :** Le nom visible est **EGEN Agent Studio**. Les noms internes (modules Python, tables existantes) ne sont **pas** renommés. Les nouveaux réglages utilisent le préfixe `EGEN_` ; les variables existantes restent acceptées. L'attribution à LangConfig et la licence MIT sont conservées et visibles (page « À propos », `NOTICE`).
**Raisons :** Limite la divergence avec l'amont et respecte la licence.

## ADR-013 — Versions de runtime
**Statut :** Acceptée
**Décision :** Python 3.12 (testé par l'amont) ; Node 22. Les autres versions prises en charge par l'amont ne sont pas garanties.

## ADR-014 — Autonomie vis-à-vis des fournisseurs de modèles
**Statut :** Acceptée
**Décision :** Les fournisseurs hébergés sont **optionnels**. Les modèles locaux (Ollama, LM Studio, serveurs compatibles OpenAI) sont de première classe. Un mode hors ligne bloque les appels sortants. Les embeddings fonctionnent avec un modèle local embarqué.

## ADR-015 — Transport des connecteurs
**Statut :** Acceptée
**Décision :** En production, les connecteurs sont atteints par **MCP via HTTP** (ou REST décrit par OpenAPI), jamais par processus local. Le transport stdio est réservé au développement.
**Raisons :** Isolation réseau, authentification, supervision, absence d'exécution de commandes locales.

## ADR-016 — Séparation api / worker / scheduler
**Statut :** Acceptée
**Décision :** Un même code, plusieurs rôles (`EGEN_ROLE`). Le rôle `all` est conservé pour le développement et la compatibilité.

## ADR-017 — Point de sauvegarde obligatoire
**Statut :** Acceptée (mise en œuvre commencée par T2.6 : `EGEN_STRICT_STARTUP` ; le repli sans point de sauvegarde pendant l'exécution reste à supprimer en T3.3)
**Décision :** En production, si la sauvegarde d'état (checkpoint) n'est pas disponible, l'exécution **échoue explicitement**. Le repli silencieux vers un agent sans mémoire est supprimé.
**Raisons :** Un agent qui oublie ou ne peut pas reprendre sans le signaler est un risque de fiabilité.

## ADR-018 — Définition d'« exécution » (run) et rapport avec les entités existantes
**Statut :** Acceptée (révisée par T1.3 : l'hypothèse initiale « réutiliser `tasks` » est abandonnée)
**Constat :** il n'existe pas d'entité d'exécution unique. Une exécution est répartie entre `tasks` (workflows lancés à la main, 26 colonnes, sans acteur), `workflow_executions` (historique), les sessions de chat (agents, en mémoire de processus et table `chat_sessions`), `background_tasks` (file générique) et `subagent_jobs`. Les colonnes d'exécution durable de `tasks` (migration 023) ne sont **pas utilisées** par le code.
**Décision :** créer une entité **`egen_runs`** propre à l'API `/v1` : c'est la source de vérité de l'exécution publique (état, acteur, `scope_ref`, entrée, résultat, budgets, échéance, clé d'idempotence) et elle **référence** l'exécution sous-jacente (`tasks.id` pour un workflow, session et fil pour un agent). Elle n'est pas fusionnée avec `tasks`.
**Raisons :** `tasks` est couplée aux workflows et n'a ni acteur ni espace de données ; l'étendre mélangerait deux contrats (interne et public) et compliquerait la synchronisation avec l'amont ; une table nouvelle se migre et se teste isolément.
**Conséquences :** T5.2 crée `egen_runs` et son exécuteur ; le moteur existant n'est pas réécrit, il est appelé par le gestionnaire de tâche `egen_run`. Les colonnes 023 restent inutilisées (échafaudage de l'amont ; elles pourront être adoptées si l'amont les active, voir [synchronisation-amont.md](operations/synchronisation-amont.md)).

## ADR-019 — Traces, métriques et suivi des appels de modèles
**Statut :** Acceptée (clôturée par T1.10)
**Décision :** OpenTelemetry pour les traces, format Prometheus pour les métriques, Langfuse **optionnel** pour l'analyse des appels de modèles (son chemin d'import actuel est à vérifier en T8.5).
**Condition de révision :** à réexaminer au démarrage de T8.2 et au plus tard le **31 mars 2027** si le SDK OpenTelemetry s'avère incompatible avec les versions de LangChain ou de FastAPI verrouillées.

## ADR-020 — Stockage des artefacts
**Statut :** Acceptée (clôturée par T1.10)
**Décision :** Système de fichiers (volume) par défaut ; `ArtifactStorePort` pour un stockage objet compatible S3 en option.
**Condition de révision :** à réexaminer au démarrage de T7.x et au plus tard le **30 juin 2027**, ou dès qu'un déploiement à plusieurs serveurs exige un stockage partagé.

## ADR-021 — Licence des développements ajoutés au fork
**Statut :** Acceptée (choix de prudence, réversible)
**Décision :** Le fichier `LICENSE` (MIT) reste inchangé et couvre LangConfig et ses parties reprises. Les développements ajoutés par CIVITAS (dossiers `backend/egen/`, `src/egen/`, `scripts/egen/`, `sdk/`, `deploy/`, `docs/egen/`) portent l'en-tête « Copyright (c) <année> CIVITAS. Tous droits réservés. » : **aucune licence n'est accordée** sur eux tant que le responsable n'en décide pas autrement par écrit. `NOTICE` l'explique.
**Raisons :** L'objectif exprimé est un produit propriétaire. Ne pas accorder de licence est réversible (on peut en accorder une plus tard) ; en accorder une est irréversible pour les copies déjà distribuées.
**Conséquences :**
- Le dépôt GitHub `amourgit/EGEN-Agent-Studio` est actuellement **public** (c'est un fork). Le code et la documentation y sont donc lisibles par tous, sans droit de réutilisation sur les ajouts. Si la confidentialité est voulue, il faut un dépôt privé : à ma connaissance GitHub ne permet pas de rendre privé un fork public, la solution usuelle est de dupliquer le dépôt vers un nouveau dépôt privé. **Décision de visibilité laissée au responsable.**
- Un fichier issu de LangConfig et modifié garde son en-tête d'origine (voir `docs/egen/operations/licence-et-en-tetes.md`).
- Cette décision est à faire valider par un juriste avant toute distribution à des tiers.

## ADR-022 — Verrouillage des dépendances Python avec uv
**Statut :** Acceptée
**Décision :** Les dépendances Python sont verrouillées dans `backend/requirements.lock.txt` et `backend/requirements-dev.lock.txt` (versions exactes + empreintes, résolution universelle pour Python 3.12) générés par `uv pip compile`. Les installations se font avec `pip install --require-hashes`. Les fichiers `requirements*.txt` de l'amont restent la source des intentions.
**Raisons :** Reproductibilité des installations et des images ; protection contre une version modifiée en amont ; résolution en quelques secondes sans installer les paquets (la pile d'apprentissage automatique pèse plusieurs Go) ; l'installation reste faisable avec `pip` seul.
**Conséquences :** Un contrôle CI vérifie la synchronisation ; un second job exécute les tests depuis le verrouillage seul. Politique : `docs/egen/operations/mise-a-jour-dependances.md`.

## ADR-023 — Flux d'événements authentifiés par en-tête, sans `EventSource`
**Statut :** Acceptée
**Décision :** L'interface et les SDK lisent les flux d'événements (SSE) avec `fetch` et un lecteur de flux, en envoyant l'en-tête `Authorization`. L'API n'accepte **pas** de jeton dans l'adresse (paramètre d'URL) et n'utilise pas de cookie pour authentifier les flux. Les deux usages d'`EventSource` de l'interface amont (`useWorkflowStream`, `HermesWorkspace`) sont migrés.
**Raisons :** `EventSource` ne permet pas d'ajouter d'en-tête. Un jeton dans l'URL est enregistré dans les journaux des proxys et l'historique du navigateur. Le chat de l'amont utilise déjà un flux lu avec `fetch`.
**Conséquences :** Le flux `/v1/runs/{id}/events` reste reprenable (`Last-Event-ID` envoyé comme en-tête par le client). T9.1 inclut la migration.

## ADR-024 — Migrations propres au fork : environnement Alembic séparé
**Statut :** Acceptée
**Décision :** Les tables et colonnes ajoutées par le fork sont gérées par un **environnement Alembic distinct** (`backend/egen/migrations/`, table de version `alembic_version_egen`), appliqué **après** les migrations de l'amont par la commande `python -m egen.bootstrap migrate` (exposée par `egen-agent migrate` avec T5.13). Aucune migration du fork n'est placée dans `backend/alembic/versions/`. Les tables du fork sont préfixées `egen_` ; elles **ne déclarent aucune clé étrangère** vers les tables de l'amont (références logiques par identifiant). Les seules modifications de tables amont sont des **ajouts de colonnes facultatives** à `background_tasks` (bail, battement de vie, génération, prochaine tentative), listées dans `rapports/modifications-amont.md`.
**Raisons :** une migration du fork placée dans la chaîne amont créerait une **deuxième tête** dès que l'amont ajoute la sienne (027, 028…) et bloquerait `upgrade head` ; deux chaînes indépendantes se synchronisent sans conflit. L'absence de clés étrangères évite qu'un changement de l'amont casse nos tables.
**Conséquences :** T2.8 implémente les deux étapes (schéma amont puis schéma `egen`) pour l'installation neuve (création depuis les modèles amont, marquage, puis chaîne `egen`) et pour la mise à jour ; le contrôle de version de démarrage (T2.8) vérifie **les deux** versions.

---

## ADR-025 — Secrets : fichiers `*_FILE` résolus dans le processus
**Statut :** Acceptée
**Décision :** Les secrets sont fournis de préférence par fichiers (`<NOM>_FILE`). Ils passent par `SecretProviderPort` (adaptateurs environnement et fichier) puis sont placés dans l'environnement **du processus** avant toute lecture. Définir à la fois `<NOM>` et `<NOM>_FILE`, ou déclarer un fichier illisible, **empêche le démarrage dans tous les modes**.
**Raisons :** le code issu de LangConfig lit ses secrets dans `os.environ` à de nombreux endroits ; les réécrire tous créerait une divergence forte avec l'amont. La valeur n'apparaît ni dans `docker inspect` ni dans l'environnement initial du processus. Aucun repli silencieux sur la clé publique ou les identifiants par défaut.
**Conséquences :** les sous-processus héritent encore des secrets ; T4.8 (environnement purgé des sous-processus) doit couvrir les noms du registre marqués secrets. Un gestionnaire de secrets externe s'intègre en montant des fichiers, ou par un nouvel adaptateur du port. La rotation de `APP_ENCRYPTION_KEY` sans ressaisie attend T4.9.

---

## ADR-026 — Interface : même origine, API relayée par le serveur web
**Statut :** Acceptée
**Décision :** L'interface compilée appelle des adresses relatives. Le serveur web de son image relaie `/api` et `/health` vers `EGEN_API_UPSTREAM`, lue au démarrage.
**Raisons :** une seule compilation pour tous les environnements ; une partie des appels hérités est déjà relative ; aucune ouverture CORS tant que l'authentification n'existe pas.
**Conséquences :** le backend doit être joignable par le serveur web, pas par le navigateur. Exposer l'interface expose l'API : la règle de `05-SECURITE.md` s'applique. Le backend voit l'adresse du serveur web ; sa limitation de débit par adresse exige `FORWARDED_ALLOW_IPS` (T2.4).

---

## Comment ajouter une décision
1. Copier un bloc ci-dessus avec le numéro suivant.
2. Renseigner statut, décision, raisons, conséquences.
3. Référencer la décision dans les tâches concernées de [07-PLAN-DE-TRAVAIL.md](07-PLAN-DE-TRAVAIL.md).
4. Tracer le changement dans [08-SUIVI.md](08-SUIVI.md).
