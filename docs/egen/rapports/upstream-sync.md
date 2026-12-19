# Journal des synchronisations avec l'amont

Politique : [operations/synchronisation-amont.md](../operations/synchronisation-amont.md). Une entrée par synchronisation, la plus récente en haut.

## 2026-12-19 — Essai de procédure (T0.9), aucune reprise conservée
**Base :** `upstream-eb786cf`. **Amont :** aucun nouveau commit sur `upstream/main` ; des branches de sécurité existent (`dependabot/*`, `codex/security-dependabot-2026-10`).
**Méthode :** espace de travail jetable (`git worktree`), `git cherry-pick --no-commit` de chaque commit, puis suppression de l'espace. Rien n'a été conservé dans le fork.

| Commit amont | Objet | Résultat |
|---|---|---|
| `af09e6a` | `vite` 7.3.6 → 7.3.8 | Appliqué sans conflit |
| `823cf72` | `cross-spawn` 7.0.6 → 7.1.2 | Appliqué sans conflit |
| `40597fb` | `dompurify` 3.4.16 → 3.5.1 | Appliqué sans conflit |
| `b00a79e` | `follow-redirects` 1.16.0 → 1.16.1 | Appliqué sans conflit |
| `115f8d7` | `source-map-js` 1.2.1 → 1.2.2 | Appliqué sans conflit |
| `248fd67` | `shell-quote` et `concurrently` | Appliqué sans conflit |
| `e9288d8` | `vite` et `@vitejs/plugin-react` (112 fichiers touchés) | **Conflit** sur `package.json` et `package-lock.json` ; modification de `vite.config.ts` |

**Conclusion :** la procédure fonctionne ; les conflits attendus sont des fichiers de verrouillage. La reprise réelle de ces correctifs se fait dans **T0.10** (ils correspondent aux avis du constat F1 de la base de référence).
