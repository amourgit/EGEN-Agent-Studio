# Sécurité de la couche agent

| | |
|---|---|
| **Statut** | Spécification cible et modèle de menaces initial — révision 1 |
| **Date** | 18 décembre 2026 |
| **Périmètre** | Socle **technique** de la couche A. Les règles d'autorisation métier et les tenants relèvent de la couche C. |

---

## 1. Point de départ constaté

LangConfig est conçu pour un usage **local et mono-utilisateur**. Aujourd'hui : aucune authentification de l'API, réglages en ligne unique, limitation de débit par IP en mémoire, CORS limité à `localhost`, sous-processus MCP et CLI sans bac à sable, aucune classe de risque d'outil. Exposer la plateforme sur un réseau **sans** la phase P4 serait dangereux. **Règle ferme : aucune instance accessible par un réseau (même interne) avant la fin de T4.1 à T4.3 ET du remplacement des `eval` d'expressions de workflow (T4.8, menace M18, exécution de code à distance sans authentification).** Jusqu'à là, l'application ne tourne que sur `localhost`.

Éléments déjà favorables : confinement des écritures de fichiers, clés de fournisseurs chiffrées en base, signature des webhooks entrants, transport HTTP public avec protection SSRF, masquage des données personnelles, approbation humaine, service d'audit.

---

## 2. Actifs à protéger

| Actif | Pourquoi |
|---|---|
| Capacité d'action des agents (outils, connecteurs) | Un agent détourné agit avec ses droits |
| Clés des fournisseurs de modèles | Coût financier, fuite de données |
| Secrets de connecteurs et de webhooks | Accès aux microservices |
| Données traitées (documents, conversations, mémoire) | Confidentialité |
| Journal d'audit | Preuve et responsabilité |
| Disponibilité de la plateforme | Les agents sont devenus un maillon d'exploitation |

---

## 3. Modèle de menaces

| # | Menace | Aujourd'hui | Parade cible | Tâches |
|---|---|---|---|---|
| M1 | Appel anonyme à l'API (lancer des agents, lire des données, lire les réglages) | **Possible** | Authentification globale sur toutes les routes sauf la santé ; démarrage refusé sans authentification hors développement | T4.1–T4.3 |
| M2 | Jeton volé ou trop puissant | n/a | Portées minimales, expiration, rotation, révocation, hachage en base, détection d'usage anormal | T4.1, T4.4 |
| M3 | Injection de consignes par le contenu d'un outil, d'une page web ou d'un document (« prompt injection ») | Non traité | Contenu d'outil marqué non fiable, aucune action privilégiée issue de contenu non fiable sans approbation, tailles bornées, résultats structurés | T4.11 |
| M4 | Détournement vers des services internes (SSRF) | Protection partielle (HTTP public) ; usage à confirmer | Liste de destinations autorisées explicite, épinglage DNS, interdiction par défaut des adresses privées sauf liste | T4.7 |
| M5 | Exécution de commandes non voulues (MCP stdio, outils CLI, harnais Codex, sous-agents JavaScript) | Pas de bac à sable | Désactivation par défaut en production, liste de commandes autorisées, environnement purgé, limites de ressources, conteneur dédié | T4.8, T7.7 |
| M6 | Sortie du répertoire de travail (liens symboliques, `..`) | Partiellement traité | Tests exhaustifs, interdiction des liens sortants | T4.8 |
| M7 | Fuite de secrets (journaux, invites, événements, sorties d'outils) | Non traité | Filtre de masquage, références de secrets, tests automatiques de fuite | T4.9, T8.1 |
| M8 | Webhook entrant falsifié ou rejoué | Signature oui ; rejeu non constaté | Secret par déclencheur, horodatage borné, cache anti-rejeu, taille limitée | T4.12 |
| M9 | Webhook sortant intercepté ou falsifié | n/a | Signature horodatée, secret par abonnement, TLS exigé | T5.7 |
| M10 | Exécution emballée (boucle, coût) | Limites partielles | Budgets (jetons, coût, durée, étapes), détection de boucle, interrupteur général | T3.9 |
| M11 | Action destructrice non validée | 2 outils seulement forcés | Classes de risque, approbation exigée pour `destructive`, politique par outil | T4.6 |
| M12 | Falsification du journal d'audit | **Le journal n'est jamais écrit** (service d'audit jamais appelé) | Chaînage cryptographique, export externe | T4.10 |
| M13 | Chaîne d'approvisionnement (dépendances, images) | Audits en CI | Versions figées avec empreintes, scan d'images, SBOM, signature | T0.8, T2.10 |
| M14 | Déni de service (volume, fichiers volumineux, flux ouverts) | Limitation par IP en mémoire | Limites partagées par jeton, tailles maximales, délais, quotas de concurrence | T3.6, T4.13 |
| M15 | Fuite de données vers un fournisseur de modèle hébergé | Possible | Mode hors ligne, modèles locaux, masquage des données personnelles configurable, choix de modèle par agent | T2.12, T7.3 |
| M16 | Cloisonnement insuffisant entre espaces de données (mémoire, fils, fichiers) | Non traité | `scope_ref` obligatoire dans les clés de mémoire, des fils et des fichiers ; tests d'isolation | T4.5, T7.4 |
| M17 | Rejeu d'une action après reprise (double exécution) | Non traité | Idempotence, clés par tentative logique, outils non idempotents jamais rejoués | T3.4, T6.3 |
| M18 | Exécution d'expressions via `eval` dans les nœuds conditionnels et de boucle (`executor.py` lignes 2876 et 2960 ; `codegen/langgraph.py` ligne 324), avec des « builtins » vides : **contournable (démontré)**, donc exécution de code à distance sans authentification | **Constaté, critique** | Évaluateur d'expressions à liste blanche (arbre syntaxique) ; tests d'évasion | T4.8 |
| M19 | Secrets lisibles par l'API : `webhook_secret` stocké en clair et renvoyé par `/api/triggers` | **Constaté** | Ne jamais renvoyer un secret après sa création ; stockage haché ou chiffré | T4.9, T4.12 |
| M20 | Limiteur de débit contournable : l'adresse du client vient d'en-têtes fournis par le client (`X-Forwarded-For`) | **Constaté** | Clé = adresse de connexion ou jeton ; proxys de confiance configurables | T3.6 |
| M21 | Clé de chiffrement par défaut publique quand `ENVIRONMENT` est absent (valeur par défaut `development`), sel fixe, pas de rotation | **Constaté** | Démarrage refusé sans environnement explicite ; sel par installation ; clés versionnées | T4.9, T2.6 |

---

## 4. Les contrôles, par thème

### 4.1 Identité et accès
- **Jetons de service :** longs, aléatoires, préfixés (`egen_…`), stockés **hachés**, montrés une seule fois ; portées, expiration, dernière utilisation.
- **Jetons OIDC :** vérification de la signature (clés publiques JWKS), de l'émetteur, de l'audience, de l'expiration ; liste blanche d'algorithmes.
- **Routes publiques :** uniquement `/healthz`, `/readyz` (et `/metrics` sur réseau restreint). Un **test automatique** parcourt toutes les routes déclarées et échoue si l'une est accessible sans authentification sans être listée comme publique (T4.3).
- **Mode développement :** désactivation de l'authentification possible **seulement** si `ENVIRONMENT=development` ET `EGEN_AUTH_MODE=none` ; avertissement visible à chaque démarrage.

### 4.2 Décision d'autorisation
Toute action sensible passe par `AuthorizationPort`. Décisions : autoriser, refuser, exiger une approbation. Le journal d'audit enregistre la décision et sa raison.

### 4.3 Outils et actions
- Chaque outil a une **classe de risque** : `read`, `write`, `destructive`.
- Approbation exigée par défaut pour `destructive` ; configurable pour `write`.
- Les outils d'origine non contrôlée (MCP stdio, CLI, harnais Codex) sont **désactivés** en profil de production sauf activation explicite.
- Les sous-agents dynamiques (JavaScript) sont désactivés par défaut en production ; si activés, avec approbation et limites de ressources.

### 4.4 Réseau
- Sortie réseau des outils filtrée par liste : destinations, plages d'adresses, ports. Les destinations internes doivent être **explicitement** autorisées.
- Mode hors ligne : toute destination Internet refusée.
- Entrée : TLS obligatoire au proxy, en-têtes de sécurité, taille de requête limitée, CORS configuré par liste (jamais `*` avec authentification).

### 4.5 Secrets
Fournisseur de secrets (`SecretProviderPort`), clés de chiffrement versionnées pour permettre la rotation, filtre de masquage appliqué aux journaux et aux événements, secrets jamais insérés dans les invites.

### 4.6 Données et isolation
`actor_id` et `scope_ref` accompagnent toutes les données d'exécution. Les espaces de mémoire, les fils de conversation et les fichiers sont **préfixés** par `scope_ref`. Des tests vérifient qu'un acteur d'un espace ne peut ni lire ni écrire dans un autre.

### 4.7 Audit
Table d'audit à chaînage de hachages (chaque ligne contient l'empreinte de la précédente) ; vérification d'intégrité par commande ; export vers un destinataire externe via `AuditSinkPort`. Événements couverts : authentification, décisions d'autorisation, création et résolution d'approbations, appels d'outils, modification d'agents et de connecteurs, gestion des jetons, changements de configuration.

### 4.8 Exécutions
Budgets, délais, nombre maximal d'étapes, détection de boucle, interrupteur général (`EGEN_AGENTS_PAUSED`), annulation propagée.

### 4.9 Chaîne d'approvisionnement
Dépendances figées avec empreintes (Python) et fichier de verrouillage (npm), audits en intégration continue, scan des images, SBOM, signature des versions, politique de mise à jour (T0.8).

---

## 5. Tests de sécurité

| Test | Tâche |
|---|---|
| Matrice route × authentification × portée (automatique) | T4.3, T4.4 |
| Tentatives SSRF (adresses privées, redirections, DNS) | T4.7 |
| Évasion de répertoire (liens symboliques, `..`, chemins absolus) | T4.8 |
| Fuite de secrets dans journaux, événements et invites | T4.9 |
| Injection de consignes via contenu d'outil (jeux de cas) | T4.11 |
| Rejeu de webhooks | T4.12 |
| Isolation entre `scope_ref` | T4.5, T7.4 |
| Analyse statique (SAST) et audits de dépendances en CI | T4.14 |
| Revue de sécurité et liste de contrôle d'intrusion interne | T10.5 |

---

## 6. Ce que la couche A ne fait pas (et laisse à la couche C)

- Gérer des comptes d'utilisateurs, des mots de passe, des rôles métier.
- Décider des droits propres à une institution.
- Séparer des organisations clientes sur la base d'un modèle d'organisation (elle **isole** par `scope_ref` opaque mais n'en connaît pas le sens).
- Faire de la conformité réglementaire propre à un secteur (elle fournit l'audit, le masquage et le mode hors ligne comme outils).

---

## 7. Divulgation et réponse aux incidents

Un fichier `SECURITY.md` (T10.7) indiquera comment signaler une vulnérabilité. En cas d'incident : activer `EGEN_AGENTS_PAUSED`, révoquer les jetons concernés, faire tourner les secrets exposés, exporter le journal d'audit, restaurer si besoin (runbooks T8.9).
