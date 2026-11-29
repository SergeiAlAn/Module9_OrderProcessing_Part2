"""Точка входа FastAPI: инициализация БД и подключение роутов."""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from core.db import init_database
from routes import build_api_router


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_database()
    yield


app = FastAPI(
    title="Order Processing API",
    version="0.2.0",
    description="Приватный backend: доступ только через Nginx во внутренней сети.",
    lifespan=lifespan,
)

# CORS (без credentials + * — иначе браузер/Swagger режет ответы)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(build_api_router())


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
