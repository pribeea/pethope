import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from .config import UPLOAD_DIR, PERFIL_UPLOAD_DIR  # noqa: F401 (garante a criação das pastas)
from .routers import (
    adocoes,
    animais,
    atividades,
    autenticacao,
    doacoes,
    ongs,
    usuarios,
)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


app = FastAPI(
    title="PetHope API",
    description="API REST do PetHope, consumida pelo frontend Vue.js",
    version="1.0.0",
)

app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def on_startup():
    logger.info("Aplicação iniciada (schema gerenciado via Alembic)")


# ================= ROUTERS =================

app.include_router(usuarios.router)
app.include_router(autenticacao.router)
app.include_router(ongs.router)
app.include_router(animais.router)
app.include_router(adocoes.router)
app.include_router(atividades.router)
app.include_router(doacoes.router)
