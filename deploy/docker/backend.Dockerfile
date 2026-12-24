# syntax=docker/dockerfile:1
# Copyright (c) 2026 CIVITAS. Tous droits réservés.
# Image du backend (T2.2). Un seul code, le rôle est l'argument : all (défaut), api, worker, scheduler, migrate.
# Construction depuis la racine du dépôt : docker build -f deploy/docker/backend.Dockerfile .
# Base figée par empreinte (à renouveler avec la politique de mise à jour des dépendances).
ARG PYTHON_IMAGE=python:3.12-slim@sha256:df5f432ededef71dda688441d1e57f631b2427541ac6cce5cf65da41745d3f76

# ---- Dépendances : uniquement le verrouillage, empreintes vérifiées
FROM ${PYTHON_IMAGE} AS deps
COPY backend/requirements.lock.txt /tmp/requirements.lock.txt
RUN python -m venv /opt/venv \
 && /opt/venv/bin/pip install --no-cache-dir --require-hashes -r /tmp/requirements.lock.txt \
 && /opt/venv/bin/pip check \
# Le verrouillage hérité de LangConfig contient les outils de test : retirés de l'image.
 && /opt/venv/bin/pip uninstall -y pytest-asyncio pytest-cov pytest-mock pytest

# ---- Modèle d'embeddings, à la révision figée par les tests (constat F3 : l'application ne s'importe pas sans lui)
FROM deps AS model
ARG INCLUDE_EMBEDDINGS=true
ARG EMBEDDING_REVISION=1110a243fdf4706b3f48f1d95db1a4f5529b4d41
ENV HF_HOME=/opt/models HF_HUB_DISABLE_PROGRESS_BARS=1
RUN mkdir -p /opt/models/hub && if [ "$INCLUDE_EMBEDDINGS" = "true" ]; then /opt/venv/bin/python -c "\
import pathlib; from huggingface_hub import snapshot_download; \
path = snapshot_download('sentence-transformers/all-MiniLM-L6-v2', revision='$EMBEDDING_REVISION', \
    ignore_patterns=['onnx/*', 'openvino/*', '*.h5', '*.ot', '*.msgpack', 'pytorch_model.bin']); \
refs = pathlib.Path(path).parents[1] / 'refs'; refs.mkdir(exist_ok=True); (refs / 'main').write_text('$EMBEDDING_REVISION')" ; fi

# ---- Exécution
FROM ${PYTHON_IMAGE} AS runtime
ARG INSTALL_BROWSER=false
# 1 : aucun accès à Hugging Face à l'exécution. Passer à 0 avec INCLUDE_EMBEDDINGS=false.
ARG HF_HUB_OFFLINE=1
# git : dépôts de code ; libgl1 et libglib2.0-0 : analyse de documents.
RUN apt-get update \
 && apt-get install -y --no-install-recommends git libgl1 libglib2.0-0 \
 && rm -rf /var/lib/apt/lists/* \
 && useradd --uid 10001 --no-create-home --home-dir /app/data --shell /usr/sbin/nologin egen
COPY --from=deps /opt/venv /opt/venv
COPY --from=model /opt/models /opt/models
# LLAMA_INDEX_CACHE_DIR : LlamaIndex ignore HF_HOME et cherche le modèle dans son propre cache.
ENV PATH=/opt/venv/bin:$PATH \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    HOME=/app/data \
    HF_HOME=/opt/models \
    HF_HUB_OFFLINE=${HF_HUB_OFFLINE} \
    LLAMA_INDEX_CACHE_DIR=/opt/models/hub \
    PLAYWRIGHT_BROWSERS_PATH=/opt/browsers \
    HOST=0.0.0.0
RUN if [ "$INSTALL_BROWSER" = "true" ]; then playwright install --with-deps chromium && rm -rf /var/lib/apt/lists/*; fi \
 && /opt/venv/bin/python -m pip uninstall -y pip \
 && /usr/local/bin/python -m pip uninstall -y pip
COPY backend /app/backend
COPY LICENSE NOTICE /app/
# Seuls emplacements inscriptibles : l'image fonctionne avec --read-only.
# Sans modèle embarqué, le cache doit être inscriptible (monter un volume sur /opt/models).
RUN if [ "$INCLUDE_EMBEDDINGS" != "true" ]; then chown -R egen:egen /opt/models; fi \
 && mkdir -p /app/data /app/backend/outputs /app/backend/storage \
 && chown -R egen:egen /app/data /app/backend/outputs /app/backend/storage
VOLUME ["/app/data", "/app/backend/outputs", "/app/backend/storage", "/tmp"]
WORKDIR /app/backend
USER egen
HEALTHCHECK --interval=15s --timeout=5s --start-period=90s --retries=5 CMD ["python", "-m", "egen.bootstrap.healthcheck"]
ENTRYPOINT ["python", "-m", "egen.bootstrap"]
CMD ["all"]
