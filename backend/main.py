import logging

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.exceptions import RequestValidationError

from .config import UPLOAD_ROOT
from .excecoes import ErroDeNegocio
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

app.mount("/uploads", StaticFiles(directory=UPLOAD_ROOT), name="uploads")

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


@app.exception_handler(ErroDeNegocio)
def tratar_erro_de_negocio(request: Request, erro: ErroDeNegocio):
    """Converte as exceções lançadas pelos serviços em respostas HTTP."""
    return JSONResponse(status_code=erro.status_code, content={"detail": erro.detail})

@app.exception_handler(RequestValidationError)
def tratar_erro_validacao(request: Request, erro: RequestValidationError):
    return JSONResponse(
        status_code=422,
        content={"detail": "Erro: verifique os dados informados."}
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
