# Copyright (c) 2026 CIVITAS. Tous droits réservés.
#
# Ce fichier fait partie d'EGEN Agent Studio. Voir NOTICE pour l'attribution
# à LangConfig (MIT) dont le projet est dérivé.
"""Faux fournisseur de modèle compatible OpenAI, pour les tests de fumée hors réseau.

Répond toujours la même phrase, en flux ou non, et fournit des embeddings factices de dimension 1024.
La variable FAKE_DELAY (secondes) ralentit chaque réponse pour simuler un modèle lent.
Lancement : uvicorn --app-dir scripts/egen/baseline fake_openai:app --port 8766
"""

import asyncio
import json
import os
import time

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, StreamingResponse

app = FastAPI()
TEXT = "Bonjour depuis le faux fournisseur."
DELAY = float(os.getenv("FAKE_DELAY", "0"))  # secondes d'attente avant chaque réponse (simule un modèle lent)


@app.get("/v1/models")
def models():
    return {"object": "list", "data": [{"id": "gpt-4o-mini", "object": "model"}]}


@app.post("/v1/embeddings")
async def embeddings(req: Request):
    body = await req.json()
    inputs = body.get("input", [])
    inputs = [inputs] if isinstance(inputs, str) else inputs
    return {
        "object": "list",
        "model": body.get("model"),
        "usage": {"prompt_tokens": 1, "total_tokens": 1},
        "data": [{"object": "embedding", "index": i, "embedding": [0.01] * 1024} for i, _ in enumerate(inputs)],
    }


@app.post("/v1/chat/completions")
async def chat(req: Request):
    body = await req.json()
    if DELAY:
        await asyncio.sleep(DELAY)
    base = {
        "id": "chatcmpl-fake",
        "object": "chat.completion",
        "created": int(time.time()),
        "model": body.get("model", "fake"),
    }
    usage = {"prompt_tokens": 5, "completion_tokens": 6, "total_tokens": 11}
    if body.get("stream"):

        def frames():
            for part in (TEXT[:15], TEXT[15:]):
                delta = {"role": "assistant", "content": part}
                choice = {"index": 0, "delta": delta, "finish_reason": None}
                yield "data: " + json.dumps({**base, "object": "chat.completion.chunk", "choices": [choice]}) + "\n\n"
            last = {"index": 0, "delta": {}, "finish_reason": "stop"}
            chunk = {**base, "object": "chat.completion.chunk", "choices": [last], "usage": usage}
            yield "data: " + json.dumps(chunk) + "\n\n"
            yield "data: [DONE]\n\n"

        return StreamingResponse(frames(), media_type="text/event-stream")
    message = {"role": "assistant", "content": TEXT}
    return JSONResponse({**base, "choices": [{"index": 0, "message": message, "finish_reason": "stop"}], "usage": usage})
