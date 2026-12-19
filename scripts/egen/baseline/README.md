# Outils de la base de référence (T0.5)

Permettent de rejouer le test de fumée décrit dans [docs/egen/rapports/baseline.md](../../../docs/egen/rapports/baseline.md) sans clé d'API ni Internet.

| Fichier | Rôle |
|---|---|
| `run_stack.sh` | Lance un faux fournisseur de modèle et l'API, exécute une commande, arrête tout |
| `fake_openai.py` | Faux fournisseur compatible OpenAI (réponse fixe, flux et embeddings factices) |
| `smoke_baseline.py` | Parcours : agent, chat, flux SSE, workflow de bout en bout |
| `shim/` | Cale d'embeddings factice, **uniquement** si `sentence-transformers` n'est pas installé |

Exemple (environnement Python du backend activé, base initialisée) :
```
export DATABASE_URL=postgresql://langconfig:langconfig_dev@localhost:5432/langconfig
scripts/egen/baseline/run_stack.sh python scripts/egen/baseline/smoke_baseline.py
```
