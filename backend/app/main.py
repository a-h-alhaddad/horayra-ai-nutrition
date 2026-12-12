"""FastAPI application. Run with: uvicorn app.main:app --host 127.0.0.1 --port 8000"""
import threading
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from starlette.middleware.trustedhost import TrustedHostMiddleware

from .ai import llm, prompts
from .api.routes import router
from .db import init_db


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    init_db()
    threading.Thread(target=llm.warm_up, args=(prompts.RAG_SYSTEM,), daemon=True).start()
    yield


app = FastAPI(title="Horayra AI Nutrition", version="0.1.0", lifespan=lifespan)
# No login yet, so only this computer may call the API.
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost", "testserver"])
app.include_router(router)
