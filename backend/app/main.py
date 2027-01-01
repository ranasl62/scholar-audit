from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database import db
from app.engine import pipeline
from app.routers.audit import router as audit_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    await db.connect()
    pipeline.clients = pipeline.AuditClients()
    yield
    if pipeline.clients:
        await pipeline.clients.aclose()
        pipeline.clients = None
    await db.close()


app = FastAPI(title=settings.app_name, version="1.0.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list or ["*"],
    allow_origin_regex=r"https://.*\.(vercel\.app|onrender\.com)",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(audit_router)


@app.get("/health")
async def health() -> dict[str, str | bool]:
    db_ok = await db.ping()
    return {
        "status": "ok" if db_ok else "degraded",
        "database": "postgres" if db.using_postgres else "local-sample",
        "ok": db_ok,
    }


@app.get("/")
async def root() -> dict[str, str]:
    return {
        "service": settings.app_name,
        "docs": "/docs",
        "search": "/api/search?q=",
    }
