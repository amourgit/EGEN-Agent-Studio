# Licences et conformité

| | |
|---|---|
| **Statut** | Cadre initial — révision 1 (l'inventaire détaillé est produit par T0.6 et T0.7) |
| **Date** | 18 décembre 2026 |
| **Avertissement** | Ce document est un cadre de travail technique. Ce n'est pas un avis juridique ; une validation par un juriste est recommandée avant toute distribution commerciale. |

---

## 1. Ce qui est constaté

| Élément | Constat |
|---|---|
| Licence du dépôt | MIT, fichier `LICENSE` |
| Mention de droits d'auteur | `Copyright (c) 2025 Cade Russell (Ghost Peony)`, présente dans `LICENSE` et en en-tête de nombreux fichiers source |
| Origine | `github.com/LangConfig/langconfig`, fork au commit `eb786cf` |

## 2. Ce que la licence MIT permet

Utilisation, copie, modification, fusion, publication, distribution, sous-licence et vente de copies, y compris dans un produit propriétaire et commercial.

## 3. Ce que la licence MIT impose

Une seule condition : **inclure la mention de droits d'auteur et le texte de la licence dans toutes les copies ou parties substantielles du logiciel.**

## 4. Règles de projet qui en découlent

1. Le fichier `LICENSE` reste **inchangé** à la racine.
2. Les en-têtes de copyright des fichiers issus de LangConfig ne sont **jamais supprimés** (un contrôle automatique le vérifie, T0.2).
3. Un fichier `NOTICE` regroupe l'attribution à LangConfig et la liste des composants tiers significatifs.
4. Le produit affiche l'attribution et la licence dans la page « À propos » (T9.6) et dans les images de conteneurs (étiquettes et fichiers `NOTICE` embarqués).
5. Le nouveau code porte l'en-tête « Copyright (c) <année> CIVITAS. Tous droits réservés. » et n'est couvert par aucune licence accordée (ADR-021). Gabarits et règles : [operations/licence-et-en-tetes.md](operations/licence-et-en-tetes.md). Le script amont `scripts/add_license_headers.py` ne doit jamais être lancé sur ce dépôt.
6. On ne prétend jamais avoir écrit le code d'origine. La propriété porte sur **les développements ajoutés**, la marque et l'identité du produit.
7. La licence MIT de LangConfig ne s'applique **qu'à LangConfig**. Elle ne change pas la licence des bibliothèques qu'il utilise.

## 5. Ce que la licence MIT ne couvre pas : points de vigilance

| Sujet | Risque | Action |
|---|---|---|
| Dépendances Python et JavaScript | Licences variées (certaines peuvent être copyleft ou à conditions) | Inventaire complet avec classement (T0.6) |
| Modèles d'IA téléchargés (par exemple modèle d'embeddings) | Conditions d'usage propres au modèle | Recensement et décision (T0.7) |
| Polices, icônes, images, illustrations | Licences propres | Recensement (T0.7) ; remplacer ce qui n'est pas libre |
| Marques « LangConfig » et noms associés | Le nom peut ne pas être librement utilisable comme marque | Le produit s'appelle EGEN Agent Studio (ADR-012) ; mention d'origine conservée |
| Services externes (fournisseurs de modèles, OAuth, Slack, etc.) | Conditions de service propres | Documentées par fournisseur ; usage optionnel (ADR-014) |
| Données traitées par les agents | Réglementation applicable (protection des données personnelles, secteur) | Hors périmètre de la couche A ; outils fournis : masquage, audit, mode hors ligne |
| Visibilité du dépôt | `amourgit/EGEN-Agent-Studio` est un fork **public** : code et documentation lisibles par tous | Décision du responsable (ADR-021) : conserver public ou dupliquer vers un dépôt privé |
| Contenus générés par IA | Propriété et conditions des fournisseurs | À examiner par le responsable avant distribution commerciale |

## 6. Procédure d'inventaire (T0.6, T0.7)

1. **Python :** extraire les licences de toutes les dépendances installées (directes et indirectes).
2. **JavaScript :** idem pour `node_modules` (production et développement).
3. **Images de conteneurs :** inventaire des paquets système (SBOM, T2.10).
4. **Classer** chaque entrée : permissive (MIT, BSD, Apache-2.0, ISC…), copyleft faible, copyleft fort, inconnue.
5. **Décider** pour chaque entrée non permissive : conserver (avec les obligations notées), remplacer, ou isoler.
6. **Consigner** dans `docs/egen/rapports/licences-dependances.csv` et résumer ici.
7. **Répéter** à chaque mise à jour de dépendances et avant chaque version (T10.8).

## 7. Obligations par catégorie (à appliquer après classement)

| Catégorie | Obligation typique |
|---|---|
| Permissive (MIT, BSD, ISC) | Conserver la mention de droits et la licence |
| Apache-2.0 | Idem, plus conserver les mentions de brevet et les fichiers `NOTICE` amont, signaler les modifications |
| Copyleft faible (par exemple LGPL, MPL) | Respecter les conditions de redistribution des modifications du composant concerné |
| Copyleft fort (par exemple GPL, AGPL) | **Signaler au responsable avant tout usage** : implications possibles sur la distribution de l'ensemble |
| Inconnue ou sans licence | Ne pas utiliser tant que non éclaircie |

## 8. Résultat de l'inventaire

À remplir par T0.6 et T0.7. Tant que ces tâches ne sont pas terminées, **aucune distribution du produit à des tiers n'est recommandée**.

| Catégorie | Nombre | Décisions |
|---|---|---|
| Permissive | — | — |
| Copyleft faible | — | — |
| Copyleft fort | — | — |
| Inconnue | — | — |
| Ressources non code | — | — |
