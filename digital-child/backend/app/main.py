"""Digital Child — API. Démarrage : crée les tables SQL et les collections Qdrant."""
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import chat, curiosity, documents, knowledge, learning, metrics
from app.db import vector
from app.db.models import Base
from app.db.session import engine


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(engine)
    vector.ensure_collections()
    yield


app = FastAPI(
    title="Digital Child",
    description="Un organisme d'apprentissage autonome (architecture PAIDEIA, V1)",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"],
                   allow_headers=["*"])

for r in (documents.router, chat.router, knowledge.router,
          curiosity.router, learning.router, metrics.router):
    app.include_router(r)


@app.get("/health")
def health():
    return {"status": "alive", "organism": "digital-child"}
