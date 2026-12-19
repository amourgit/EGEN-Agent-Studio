# Glossaire

| | |
|---|---|
| **Statut** | Référence — révision 1 |
| **Date** | 18 décembre 2026 |

Chaque terme technique employé dans le dossier est défini ici, en langage simple.

---

## A

**Acteur (Actor)** — Celui qui fait une requête : une application (jeton de service) ou une personne (jeton d'identité). Identifié par `actor_id`.

**Adaptateur** — Implémentation concrète d'un port. Exemple : l'adaptateur « jetons de service » du port d'identité.

**Agent** — Programme piloté par un modèle de langage qui peut réfléchir, appeler des outils et produire un résultat.

**Agent profond (Deep Agent)** — Agent doté d'une liste de tâches, d'un système de fichiers et de la capacité de déléguer à des sous-agents, fourni par la bibliothèque Deep Agents.

**Air-gapped (hors ligne)** — Réseau sans accès à Internet.

**Alembic** — Outil qui applique des modifications versionnées (migrations) au schéma de la base de données.

**API** — Interface de programmation : ensemble de requêtes qu'un programme peut envoyer à un autre.

**Approbation** — Validation humaine demandée avant qu'une action risquée soit exécutée. Aussi appelée HITL.

**Artefact** — Fichier produit par une exécution (rapport, export…).

**Audit (journal d')** — Registre des événements importants (qui a fait quoi, quand, avec quelle décision).

## B

**Bail (lease)** — Réservation d'une tâche par un travailleur pour une durée limitée. S'il s'arrête, le bail expire et un autre reprend.

**Battement de vie (heartbeat)** — Signal régulier d'un travailleur qui prouve qu'il est toujours actif.

**Bus d'événements** — Canal par lequel les composants s'envoient des messages sans se connaître directement.

## C

**Checkpoint (point de sauvegarde)** — Copie de l'état d'une exécution enregistrée en base à chaque étape, qui permet de reprendre après un arrêt ou une pause.

**CLI** — Programme utilisé en ligne de commande (ici `egen-agent`).

**CloudEvents** — Format standard d'enveloppe pour décrire un événement.

**Compose (Docker Compose)** — Outil qui lance plusieurs conteneurs décrits dans un fichier.

**Connecteur** — Service de la couche B qui relie les agents à un microservice et respecte le contrat de connecteur.

**Conteneur** — Environnement isolé qui embarque une application et ses dépendances.

**Contrat de connecteur** — Règles que doit respecter un connecteur : manifeste, en-têtes d'appel, réponses, idempotence, simulation, santé.

**CORS** — Mécanisme du navigateur qui limite les sites autorisés à appeler une API.

## D

**Déclencheur (trigger)** — Ce qui lance une exécution : planning, webhook, message de bus, fichier modifié.

**Délégation** — Fait, pour un agent, de confier une partie du travail à un sous-agent.

**Destructif (classe de risque)** — Action difficile ou impossible à annuler (suppression, arrêt de service).

**Disjoncteur (circuit breaker)** — Mécanisme qui cesse temporairement d'appeler un service en panne pour ne pas l'aggraver.

**Dry-run (simulation)** — Exécution qui décrit ce qui serait fait sans rien modifier.

## E

**Embeddings** — Représentation numérique d'un texte qui permet de chercher par sens plutôt que par mots exacts.

**Essaim (swarm)** — Modèle multi-agents où des agents pairs se passent la main selon leurs spécialités.

**Événement** — Message qui annonce qu'un fait s'est produit (`run.succeeded`).

**Exécution (run)** — Une réalisation d'un agent ou d'un workflow, de la demande au résultat.

**Egress (sortie réseau)** — Connexions sortantes de la plateforme vers d'autres machines.

## F

**FastAPI** — Cadre Python utilisé pour construire l'API.

## G

**GitOps / en code** — Pratique qui consiste à décrire la configuration dans des fichiers versionnés dans Git et à les appliquer automatiquement.

**Graphe** — Ensemble d'étapes (nœuds) reliées entre elles qui décrit un workflow.

## H

**Hachage** — Transformation à sens unique d'une valeur (par exemple un jeton) en empreinte : on peut vérifier une valeur sans la stocker.

**Helm** — Outil de paquetage pour Kubernetes.

**HITL (human in the loop)** — Humain dans la boucle : voir *Approbation*.

**HMAC** — Signature qui prouve qu'un message vient de quelqu'un qui connaît un secret partagé et n'a pas été modifié.

## I

**Idempotence** — Propriété d'une opération qui, répétée plusieurs fois, a le même effet qu'une seule fois.

**Injection de consignes (prompt injection)** — Attaque qui glisse des instructions malveillantes dans un contenu lu par l'agent (page web, document, résultat d'outil).

## J

**JWT** — Jeton signé contenant des informations sur l'appelant.

**JWKS** — Liste de clés publiques servant à vérifier la signature des JWT.

## K

**Kubernetes** — Système d'orchestration de conteneurs sur plusieurs machines.

## L

**LangChain** — Bibliothèque qui fournit les briques de base : modèles, outils, middlewares.

**LangConfig** — Plateforme libre (licence MIT) sur laquelle ce projet est fondé.

**LangGraph** — Moteur qui exécute des graphes d'agents avec sauvegarde d'état.

**LISTEN/NOTIFY** — Fonction de PostgreSQL pour signaler à d'autres connexions qu'un changement a eu lieu.

**Lettres mortes (dead letter)** — File où l'on place les tâches ou messages qui ont échoué trop de fois, pour examen.

## M

**MCP (Model Context Protocol)** — Protocole standard pour qu'un agent découvre et appelle des outils fournis par un autre programme.

**Middleware** — Code qui s'insère avant ou après chaque appel de modèle ou d'outil pour ajouter une fonction (cache, limites, masquage de données).

**Migration** — Modification versionnée du schéma de la base de données.

## O

**OIDC** — Standard d'identité qui permet à un fournisseur d'identité de délivrer des jetons vérifiables.

**OpenAPI** — Format standard de description d'une API.

**OpenTelemetry** — Standard pour produire des traces, métriques et journaux.

**Outbox** — Table où l'on écrit les événements à envoyer, dans la même transaction que le changement qu'ils annoncent, pour ne jamais les perdre.

**Outil (tool)** — Capacité qu'un agent peut appeler (lire un fichier, interroger un service).

## P

**pgvector** — Extension de PostgreSQL pour stocker et chercher des embeddings.

**Port** — Contrat (interface) défini par la couche A, que les autres couches peuvent implémenter. Voir *Adaptateur*.

**PostgreSQL** — Base de données relationnelle utilisée par la plateforme.

**Prometheus** — Outil de collecte de métriques.

## Q

**QuickJS** — Petit interpréteur JavaScript utilisé par Deep Agents pour exécuter du code de coordination dans un espace isolé.

## R

**RAG** — Technique qui consiste à retrouver des documents pertinents et à les fournir au modèle avant qu'il réponde.

**Répliquable** — Qui peut tourner en plusieurs exemplaires en parallèle.

**Rôle (de processus)** — Fonction du programme choisie au lancement : `api`, `worker`, `scheduler`, `delivery`, `migrate`, `all`.

**Runbook** — Procédure d'exploitation pas à pas pour une situation précise.

**Runtime (moteur d'exécution)** — Composant qui exécute les agents. Ici : LangGraph (par défaut), Google ADK, Anthropic Managed Agents.

## S

**SBOM** — Inventaire détaillé de tous les composants logiciels d'un produit.

**`scope_ref`** — Valeur opaque, fournie par la couche C, qui sépare les espaces de données. La couche A la transporte sans en comprendre le sens.

**Secret** — Mot de passe, clé ou jeton à protéger.

**SSE (Server-Sent Events)** — Technique qui permet au serveur d'envoyer un flux continu d'événements au navigateur ou à un client.

**SSRF** — Attaque qui pousse un serveur à appeler une adresse interne qu'il ne devrait pas joindre.

**stdio** — Mode de communication où un programme parle à un autre via ses entrées et sorties standard (processus local).

**Superviseur** — Modèle multi-agents où un agent chef répartit le travail entre des agents spécialisés.

## T

**Tenant** — Organisation cliente isolée des autres au sein d'une même plateforme (géré par la couche C).

**Thread (fil)** — Une conversation avec son historique.

**Traceparent** — En-tête standard qui transporte l'identifiant d'une trace entre services.

**Travailleur (worker)** — Processus qui prend les tâches en file et exécute les agents.

## W

**Webhook** — Appel HTTP envoyé automatiquement à une adresse quand un événement se produit.

**Workflow** — Enchaînement d'étapes (agents, conditions, approbations) décrit sous forme de graphe.
