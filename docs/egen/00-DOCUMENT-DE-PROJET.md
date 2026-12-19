# EGEN Agent Studio — Document de projet officiel

| | |
|---|---|
| **Statut** | Référence du projet — révision 1 |
| **Date** | 18 décembre 2026 |
| **Dépôt** | `github.com/amourgit/EGEN-Agent-Studio` |
| **Fondation** | Fork de LangConfig (`github.com/LangConfig/langconfig`), licence MIT, figé au commit `eb786cf` (1er octobre 2026) |
| **Responsable** | Samuel — fondateur de CIVITAS |
| **Documents associés** | Voir [README.md](README.md) pour l'ordre de lecture |

> Les mots techniques sont définis dans le [glossaire](10-GLOSSAIRE.md). Chaque fois qu'un fait concernant le code existant est cité, il a été constaté dans le dépôt (voir [01-ETAT-DES-LIEUX-LANGCONFIG.md](01-ETAT-DES-LIEUX-LANGCONFIG.md)). Tout ce qui est écrit « cible » ou « à construire » n'existe pas encore.

---

## 1. En une phrase

**EGEN Agent Studio est la couche agent de l'écosystème CIVITAS/EGEN : une plateforme autonome qui permet de concevoir, exécuter, superviser et déployer des agents d'IA avancés, et qui expose des interfaces stables pour que d'autres couches (connecteurs, métier) lui parlent et qu'elle agisse vers l'extérieur.**

---

## 2. Contexte

### 2.1 L'écosystème

CIVITAS construit des plateformes numériques pour des institutions éducatives et civiques, principalement au Gabon (plateformes d'éducation, actualités civiques, assistants d'IA, applications internes). L'ensemble s'appelle l'écosystème **EGEN/CIVITAS**. Il est composé de nombreux microservices, applications et outils numériques.

### 2.2 Le besoin

Les agents d'IA doivent pouvoir, à terme, assister et piloter l'écosystème : comprendre une demande, planifier, appeler les bons services, demander une validation humaine quand c'est risqué, et rendre compte. Cela suppose une plateforme d'agents **solide, autonome et opérable**, avant même de la brancher aux services.

### 2.3 Pourquoi partir de LangConfig

LangConfig fournit déjà, sous licence MIT, une base large et fonctionnelle : un moteur d'agents (LangChain, LangGraph, Deep Agents), un éditeur visuel de workflows, une API, une persistance PostgreSQL, du RAG, des déclencheurs, une pause d'approbation humaine et une interface web. Repartir de zéro coûterait des mois pour un résultat équivalent. En revanche LangConfig est conçu comme **un outil local mono-utilisateur** : il lui manque ce qui rend une plateforme exploitable en production (déploiement, sécurité de l'API, exécution distribuée, interfaces d'intégration). Le projet consiste à combler cet écart.

---

## 3. Les trois couches et la place de ce projet

L'architecture globale de l'écosystème est découpée en couches indépendantes, chacune dans son propre projet.

```
┌────────────────────────────────────────────────────────────────┐
│ COUCHE C — Couches métier                    (projet à part)   │
│ politiques d'autorisation métier, tenants (organisations),     │
│ gouvernance, règles de l'institution, applications métier      │
└───────────────▲────────────────────────────────────────────────┘
                │ utilise l'API de la couche A, branche ses règles
                │ via les « ports » (points d'extension) de la couche A
┌───────────────┴────────────────────────────────────────────────┐
│ COUCHE B — Connecteurs                      (projet suivant)   │
│ passerelles contrôlées entre les agents et chaque microservice │
│ de l'écosystème ; respecte le « contrat de connecteur » de A   │
└───────────────▲────────────────────────────────────────────────┘
                │ s'enregistre auprès de A, reçoit les appels d'outils
┌───────────────┴────────────────────────────────────────────────┐
│ COUCHE A — Agents  = EGEN AGENT STUDIO      (CE PROJET)        │
│ conception, exécution, supervision, déploiement des agents ;   │
│ interfaces vers l'extérieur ; socle de sécurité et d'exploit.  │
└────────────────────────────────────────────────────────────────┘
```

| Couche | Rôle | Statut | Dans ce dépôt ? |
|---|---|---|---|
| **A — Agents** | Faire vivre les agents : les définir, les exécuter, les superviser, les déployer, et offrir des interfaces d'entrée et de sortie | **Ce projet** | Oui |
| **B — Connecteurs** | Relier de façon contrôlée les agents aux microservices | Projet suivant | Non (seul le **contrat** est défini ici) |
| **C — Métier** | Politiques, tenants, règles propres à chaque institution | Projet à part | Non (seuls les **points d'extension** sont prévus ici) |

**Règle de frontière :** la couche A ne contient aucune règle métier. Elle fournit des mécanismes techniques (identifier un appelant, demander une décision, porter un contexte opaque) et des valeurs par défaut simples qui lui permettent de fonctionner seule. Les couches B et C se branchent sur ces mécanismes sans modifier le code de A.

---

## 4. Ce que sera EGEN Agent Studio (capacités cibles)

### 4.1 Concevoir
- Éditeur visuel de workflows (graphes d'étapes) et constructeur d'agents, hérités de LangConfig.
- **Définitions d'agents « en code »** : un agent ou un workflow est décrit dans un fichier versionné (Git), validé et appliqué de façon reproductible.
- Bibliothèque de modèles d'agents, compétences (skills), outils.

### 4.2 Exécuter
- Agents profonds (Deep Agents) : liste de tâches, système de fichiers, délégation à des sous-agents.
- Modèles de coordination : superviseur (un chef qui délègue) et essaim (agents pairs qui se passent la main).
- Exécution **durable** : l'état est sauvegardé à chaque étape (checkpoint), un arrêt brutal ne perd pas le travail.
- Exécution **distribuée** : les processus API, travailleurs (workers) et planificateur sont séparés et peuvent être répliqués.
- Garde-fous : budgets (jetons, coût, durée, étapes), annulation, échéances, interrupteur d'arrêt général.
- Approbation humaine configurable avant toute action risquée.

### 4.3 Communiquer (interfaces vers l'extérieur)
- **API publique versionnée** (`/v1`), authentifiée, décrite par une spécification OpenAPI.
- Flux d'événements temps réel (SSE) reprenables, et événements sortants signés (webhooks) avec reprise sur échec.
- Bus d'événements externes (entrée et sortie) par adaptateurs.
- **Serveur MCP** (exposer les agents comme outils) et **client MCP** (appeler des outils externes).
- Import d'outils depuis une spécification OpenAPI.
- Ligne de commande et kits de développement (SDK) Python et TypeScript.
- **Contrat de connecteur** : la règle que suivront les connecteurs de la couche B.

### 4.4 Déployer et exploiter (autonomie d'infrastructure)
- Images de conteneurs, orchestration Docker Compose, puis Kubernetes.
- Installation, mise à jour, retour arrière, sauvegarde et restauration documentées et testées.
- Mode **hors ligne** (sans Internet), avec modèles locaux possibles.
- Observabilité complète : journaux structurés, traces, métriques, tableaux de bord, alertes.
- Chaîne de livraison sécurisée : versions figées, scan de vulnérabilités, inventaire des composants (SBOM), images signées.

### 4.5 Se protéger (socle de sécurité technique)
- Authentification de toutes les routes, jetons de service et vérification de jetons d'identité externes (OIDC).
- Contrôle de la sortie réseau, confinement des outils, protection des secrets, journal d'audit.
- Défenses contre l'injection de consignes malveillantes via le contenu des outils.

---

## 5. Ce que le projet ne sera pas (hors périmètre)

| Hors périmètre | Où cela se fait |
|---|---|
| Règles d'autorisation métier (« qui a le droit de faire quoi dans quelle institution ») | Couche C |
| Gestion des tenants (organisations clientes), facturation, quotas commerciaux | Couche C |
| Annuaire d'utilisateurs, gestion des comptes finaux, SSO d'entreprise | Couche C (la couche A sait seulement **vérifier** un jeton) |
| Connecteurs vers chaque microservice | Couche B |
| Applications métier (éducation, actualités, etc.) | Projets existants de l'écosystème |
| Entraînement ou hébergement de modèles d'IA | Hors projet (la couche A **utilise** des modèles, hébergés ou locaux) |

---

## 6. Ce que signifie « autonome »

Le mot est employé dans un sens précis, validé par le responsable du projet :

1. **Autonomie d'infrastructure.** La couche A embarque tout ce qu'il lui faut pour tourner : base de données, file de travail, bus d'événements, stockage, supervision. Aucun service tiers obligatoire.
2. **Autonomie de déploiement.** On peut l'installer, la mettre à jour, la sauvegarder et la restaurer seul, y compris dans un réseau fermé.
3. **Autonomie d'interfaces.** Elle a toutes les interfaces nécessaires pour communiquer avec l'extérieur et agir (API, événements, MCP, CLI, SDK, contrat de connecteur), même si LangConfig ne les avait pas.

« Autonome » **ne veut pas dire** que les agents agissent sans contrôle. Le niveau de liberté des agents est un réglage (lecture seule, proposition, exécution avec approbation, exécution dans un périmètre) qui relève de la configuration et de la couche C, jamais d'un comportement implicite.

---

## 7. Principes directeurs

1. **Ports et adaptateurs.** Tout ce qui dépend du contexte (identité, décision d'autorisation, secrets, stockage, bus, outils, connaissance) est défini par un contrat (« port ») avec une implémentation par défaut (« adaptateur »). Les autres couches remplacent l'adaptateur, pas le code.
2. **Sécurisé par défaut.** Hors mode développement, la plateforme refuse de démarrer sans authentification configurée.
3. **Aucune dépendance cloud obligatoire.** Les fournisseurs de modèles hébergés restent optionnels.
4. **Configuration et agents en code.** Tout est reproductible depuis des fichiers versionnés.
5. **Observable.** Chaque exécution peut être suivie de bout en bout (identifiant de corrélation).
6. **Compatible avec l'amont.** Le nouveau code est isolé dans des dossiers dédiés (`backend/egen/`, `src/egen/`, `deploy/`, `docs/egen/`) et touche le moins possible les fichiers de LangConfig, afin de pouvoir reprendre ses correctifs de sécurité.
7. **Preuve par les tests.** Une fonctionnalité n'est terminée que si elle est testée, y compris les cas de panne.
8. **Décisions écrites.** Chaque choix structurant est consigné dans [06-DECISIONS-ARCHITECTURE.md](06-DECISIONS-ARCHITECTURE.md).

---

## 8. Fondation technique (constatée dans le dépôt)

| Domaine | Technologie | Version / remarque |
|---|---|---|
| Backend | Python, FastAPI, Uvicorn | Python 3.11–3.13 (3.12 testé) ; FastAPI 0.136.3 ; Uvicorn 0.49.0 |
| Agents | LangChain | `>=1.3.11,<2` |
| Graphes d'exécution | LangGraph | `>=1.2.6,<1.3` ; persistance `langgraph-checkpoint-postgres` |
| Agents profonds | Deep Agents | `deepagents[quickjs] >=0.6.12,<0.7` ; interpréteur QuickJS |
| Multi-agents | `langgraph-supervisor`, `langgraph-swarm`, `langgraph-bigtool` | non figés |
| Autres moteurs | Google ADK, Anthropic Managed Agents | moteurs alternatifs derrière l'abstraction `AgentRuntime` |
| Base de données | PostgreSQL 16 + pgvector | image `pgvector/pgvector:pg16` |
| ORM / migrations | SQLAlchemy 2.0.50, Alembic 1.18.4 | 26 fichiers de migration |
| RAG | LlamaIndex, pgvector, sentence-transformers | embeddings locaux possibles |
| Modèles pris en charge | OpenAI, Anthropic, Google, Ollama, LM Studio | |
| Frontend | React 19, TypeScript, Tailwind CSS 4, Vite 7 | éditeur de graphes React Flow 11, Three.js, Zustand, TanStack Query |
| Application bureau | Tauri | expérimental, non testé de bout en bout par l'amont |
| Qualité | pytest, Ruff, Biome, TypeScript, Playwright | CI GitHub Actions |

Taille approximative du code : 117 800 lignes de Python (tests et exemples compris), 76 800 lignes de TypeScript, 689 fichiers, 295 routes d'API (couples méthode-chemin, mesurés), 36 tables de base de données.

---

## 9. Acteurs et usages

| Acteur | Ce qu'il fait avec la couche A |
|---|---|
| **Opérateur** | Installe, met à jour, sauvegarde, surveille la plateforme |
| **Concepteur d'agents** | Crée et teste des agents et workflows (éditeur visuel ou fichiers) |
| **Couche B (connecteurs)** | S'enregistre comme fournisseur d'outils, reçoit les appels d'outils contrôlés |
| **Couche C (métier)** | Appelle l'API pour lancer des agents, branche ses politiques via les ports, reçoit les événements |
| **Applications de l'écosystème** | Lancent des agents et reçoivent leurs résultats via l'API et les événements |
| **Approbateur humain** | Valide ou refuse les actions risquées proposées par un agent |

---

## 10. Objectifs non fonctionnels (à valider par les tests de charge)

Ces valeurs sont des **objectifs de départ** à confirmer ou corriger en tâches T10.4 et T10.6 ; elles ne sont pas encore mesurées.

| Domaine | Objectif de départ |
|---|---|
| Disponibilité de l'API | Redémarrage d'un composant sans perte d'exécution en cours |
| Reprise après arrêt brutal d'un travailleur | Exécution reprise automatiquement depuis le dernier checkpoint |
| Restauration après sinistre | Procédure documentée, testée régulièrement ; RPO/RTO mesurés |
| Sécurité | Toutes les routes authentifiées sauf santé ; aucun secret dans les journaux |
| Observabilité | Toute exécution traçable par identifiant de corrélation |
| Installation | Installation complète depuis un poste vierge en suivant uniquement la documentation |
| Hors ligne | Fonctionnement complet sans accès Internet avec un modèle local |

---

## 11. Livrables du projet

1. Le code source du fork (couche A), versionné et livré en versions numérotées.
2. Les images de conteneurs signées et les manifestes de déploiement (Compose, Kubernetes).
3. La spécification OpenAPI `/v1`, le catalogue d'événements, les SDK Python et TypeScript, la CLI.
4. Le **contrat de connecteur** et son kit de conformité (pour la couche B).
5. Les **ports** documentés (pour la couche C).
6. La documentation complète (opérateur, développeur d'agents, développeur de connecteurs, référence API).
7. Les rapports de tests (charge, résilience, sécurité, restauration).

---

## 12. Critères de réussite de la version 1.0

La version 1.0 est atteinte quand **tous** les points suivants sont vrais :

- [ ] Installation, mise à jour, retour arrière, sauvegarde et restauration réussis sur un environnement vierge, en suivant la documentation.
- [ ] Fonctionnement vérifié hors ligne avec un modèle local.
- [ ] Toute route d'API exige une authentification, sauf la santé (test automatique).
- [ ] Une exécution survit à l'arrêt brutal d'un travailleur (test de résilience).
- [ ] L'API `/v1`, les événements sortants signés, le serveur et le client MCP fonctionnent de bout en bout.
- [ ] Un connecteur de référence passe le kit de conformité.
- [ ] Les ports d'identité, de décision, de secrets, d'événements et de stockage ont chacun un adaptateur par défaut et un adaptateur alternatif testé.
- [ ] Journaux, traces, métriques et tableaux de bord disponibles ; alertes de base définies.
- [ ] Inventaire des licences et SBOM publiés ; aucune vulnérabilité critique connue non traitée.
- [ ] Documentation complète et vérifiée par une personne qui n'a pas écrit le code.

---

## 13. Risques et parades

| Risque | Gravité | Parade |
|---|---|---|
| Divergence avec l'amont (LangConfig évolue vite) | Moyenne | Code isolé dans des dossiers dédiés, commit de référence figé, synchronisation planifiée (T0.9) |
| Dépendances très récentes et serrées (LangGraph, Deep Agents) | Moyenne | Verrouillage strict, tests de non-régression, mises à jour planifiées |
| API sans authentification aujourd'hui | **Haute** | Phase 4, tâches T4.1 à T4.3, avant toute exposition réseau |
| Exécution mono-processus (bus et caches en mémoire) | Haute | Phase 3 |
| Outils pouvant lancer des processus locaux | Haute | T4.8, désactivation par défaut des modules à risque |
| Dérive de périmètre vers le métier | Moyenne | Règle de frontière (section 3) et revue de chaque ajout |
| Fonctions expérimentales instables | Moyenne | Désactivation par option (ADR-011), évaluation avant usage |
| Licences de dépendances ou de ressources incompatibles | Moyenne | Inventaire complet (T0.6, T0.7), revue finale (T10.8) |
| Coûts d'usage des modèles hébergés | Moyenne | Budgets par exécution, suivi des coûts, modèles locaux |

---

## 14. Feuille de route résumée

| Phase | Objet |
|---|---|
| P0 | Cadrage et socle du dépôt |
| P1 | Audit technique approfondi |
| P2 | Construction, paquetage et déploiement autonome |
| P3 | Fiabilité d'exécution et montée en charge |
| P4 | Socle de sécurité |
| P5 | Interfaces externes |
| P6 | Contrat de connecteur côté agent |
| P7 | Moteur agentique : consolidation et définitions en code |
| P8 | Observabilité et exploitation |
| P9 | Interface d'administration et identité du produit |
| P10 | Qualité, documentation, recette, version 1.0 |

Le détail des tâches, de leurs dépendances et de leurs critères de validation est dans [07-PLAN-DE-TRAVAIL.md](07-PLAN-DE-TRAVAIL.md). L'avancement est dans [08-SUIVI.md](08-SUIVI.md).
