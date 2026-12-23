# Avis de sécurité de la base de référence (T0.10)

| | |
|---|---|
| **Date** | 19 décembre 2026 |
| **Constat traité** | F1 de [baseline.md](baseline.md) : `npm audit` échouait sur la base amont |
| **Résultat** | JavaScript : **0 vulnérabilité** (14 avant). Python : **0 vulnérabilité** sur les 332 paquets du verrouillage complet |

## 1. JavaScript

| Avant | Après |
|---|---|
| 14 paquets : 4 critiques, 5 élevés, 1 modéré, 4 faibles | 0 |

| Paquet | Avant | Après | Moyen |
|---|---|---|---|
| `vite` (critique) | 7.3.6 | 7.3.8 | Commit amont `af09e6a` repris |
| `cross-spawn` (critique) | 7.0.6 | 7.1.2 | Commit amont `823cf72` repris |
| `shell-quote`, `concurrently` (critiques) | — | 1.12.0, 10.0.6 | Commit amont `248fd67` repris |
| `dompurify` (élevé) | 3.4.16 | 3.5.1 | Commit amont `40597fb` repris |
| `source-map-js` (élevé) | 1.2.1 | 1.2.2 | Commit amont `115f8d7` repris |
| `follow-redirects` (élevé) | 1.16.0 | 1.16.3 | Reprise de `b00a79e` (1.16.1, encore signalé) puis `npm audit fix` |
| `react-router`, `react-router-dom` (élevés) | — | 7.18.8 | `npm audit fix` (mise à jour compatible) |
| `semver` (modéré) | — | 6.3.2 | `npm audit fix` |
| `katex` et ses dérivés (4 faibles, pollution de prototype) | 0.16.x | **0.19.1** | Dépendance portée à `^0.19.1` **et** surcharge `overrides` pour que `rehype-katex` et `micromark-extension-math` utilisent aussi 0.19.1 |

Les commits amont repris l'ont été avec `git cherry-pick -x` (la mention du commit d'origine figure dans chaque message). Le commit amont `e9288d8` (montée de `vite` et `@vitejs/plugin-react`, 112 fichiers) n'a **pas** été repris : une fois `vite` en 7.3.8, il n'est plus nécessaire.

### Changement de version majeure : KaTeX 0.16 → 0.19
KaTeX sert à afficher les formules mathématiques (via `rehype-katex`, dans trois fichiers : `AnimatedTextReveal.tsx`, `WorkflowResults.tsx`, `exportHelpers.ts`). Le correctif de l'avis n'existe qu'en 0.19. Vérification faite : rendu d'une formule en ligne et d'une formule en bloc par `react-markdown` + `remark-math` + `rehype-katex` : correct, sans erreur KaTeX. Un contrôle visuel dans l'interface reste conseillé lors de T9.9.

### Contrôles après changement
`npm audit --audit-level=low` : 0 vulnérabilité. `npm run check:interfaces`, `npm run build` (avec la vérification des modules chargés à la demande) et les 8 tests navigateur Hermes : réussis.

## 2. Python

`pip-audit` lancé sur le **verrouillage complet** (`backend/requirements.lock.txt`, pile d'apprentissage automatique comprise) : 332 paquets audités, aucune vulnérabilité connue. Cela lève la réserve de la base de référence (audit partiel, 289 paquets).

La politique d'exceptions de l'amont (`security/dependency-exceptions.json`) contient une exception `nltk` **expirée depuis le 8 octobre 2026** ; l'audit actuel ne signale plus rien, l'exception n'est donc plus utile et pourra être retirée lors d'une revue de ce fichier.

## 3. À surveiller
De nouveaux avis apparaissent régulièrement : le contrôle `npm audit` de la CI amont échoue dès qu'un avis est publié. La procédure de réaction est dans [operations/mise-a-jour-dependances.md](../operations/mise-a-jour-dependances.md) (§4, « Immédiatement »).

## 4. Suivi des nouveaux avis

| Date | Avis | Paquets | Traitement |
|---|---|---|---|
| 21 décembre 2026 | `parse5` : déni de service par mauvais appariement d'un demi-substitut Unicode (GHSA-wp8c-jm64-5g84), gravité haute, versions 7.0.0 à 8.1.0 ; entraîne `hast-util-from-html` et `hast-util-raw` | `parse5` 7.3.0 → 8.1.1 | `npm audit fix` (mise à jour compatible) ; lint, types, construction et 8 tests navigateur réussis ; `npm audit` : 0 vulnérabilité |
| 23 décembre 2026 | `axios` : exception non rattrapée dans le nettoyage du signal d'une requête `fetch` (GHSA-6746-99mh-37fc), gravité haute, versions 1.7.6 à 1.20.0 | `axios` → version corrigée | `npm audit fix` (mise à jour compatible) ; contrôles frontend réussis ; `npm audit` : 0 vulnérabilité |

Cet avis est apparu **le jour même** de la clôture de T0.10 : la CI amont échoue dès qu'un avis est publié. La réaction « immédiate » de la politique de dépendances s'applique sans passer par une tâche du plan (maintenance) ; chaque cas est ajouté à ce tableau.
