import logging

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlmodel import Session, select
from werkzeug.security import check_password_hash

from ..auth import criar_token
from ..database import get_session
from ..dependencias import ong_logada, usuario_logado
from ..models import Ong, User
from ..schemas import (
    LoginUsuario, MeResponse,
)

logger = logging.getLogger(__name__)


router = APIRouter(prefix="/api/auth", tags=["Autenticação"])


@router.post("/login")
def login_usuario(dados: LoginUsuario, db: Session = Depends(get_session)):
    logger.info(f"Tentativa de login: {dados.email}")
    
    user = db.exec(select(User).where(User.email == dados.email)).first()

    if user and check_password_hash(user.senha, dados.senha):
        token = criar_token(
            user.id,
            user.nome,
            tipo_sessao="usuario",
            tipo_usuario=user.tipo,
        )
        logger.info(f"Login bem-sucedido: {user.id} - {user.email}")
        return {
            "ok": True,
            "nome": user.nome,
            "tipo": user.tipo,
            "access_token": token,
            "token_type": "bearer",
        }

    logger.warning(f"Tentativa de login falhou: {dados.email}")
    raise HTTPException(status_code=401, detail="Login inválido")


@router.post("/logout")
def logout(request: Request):
    # JWT é stateless: o logout efetivo acontece no cliente, que descarta o token.
    usuario = usuario_logado(request)
    ong = ong_logada(request)
    logger.info(
        f"Logout realizado: user_id={usuario['id'] if usuario else None}, "
        f"ong_id={ong['id'] if ong else None}"
    )
    return {"ok": True}


@router.get("/me", response_model=MeResponse)
def me(
    request: Request,
    db: Session = Depends(get_session),
):
    usuario = usuario_logado(request)

    if usuario:
        user = db.get(User, usuario["id"])

        return MeResponse(
            autenticado=True,
            tipo_sessao="usuario",
            id=usuario["id"],
            nome=usuario["nome"],
            tipo_usuario=usuario["tipo"],
            foto=user.foto if user else None,
        )

    ong = ong_logada(request)

    if ong:
        ong_db = db.get(Ong, ong["id"])

        return MeResponse(
            autenticado=True,
            tipo_sessao="ong",
            id=ong["id"],
            nome=ong["nome"],
            foto=ong_db.foto if ong_db else None,
        )

    return MeResponse(
        autenticado=False
    )