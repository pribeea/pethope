import logging
from uuid import uuid4
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Request, status, UploadFile, File
from sqlmodel import Session, select
from werkzeug.security import generate_password_hash

from ..config import PERFIL_UPLOAD_DIR
from ..database import get_session
from ..dependencias import ong_logada, usuario_logado
from ..models import Ong, User
from ..schemas import (
    UserCreate, UserRead,
)

logger = logging.getLogger(__name__)


router = APIRouter(prefix="/api", tags=["Usuários"])


@router.post("/users", response_model=UserRead, status_code=status.HTTP_201_CREATED)
def cadastrar_usuario(dados: UserCreate, db: Session = Depends(get_session)):
    logger.info(f"Tentativa de cadastro de usuário: {dados.email}")
    
    existente = db.exec(select(User).where(User.email == dados.email)).first()
    if existente:
        logger.warning(f"Tentativa de cadastro com email já existente: {dados.email}")
        raise HTTPException(status_code=409, detail="Email já existe")

    user = User(
        nome=dados.nome,
        email=dados.email,
        senha=generate_password_hash(dados.senha),
        tipo=dados.tipo,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    
    logger.info(f"Usuário cadastrado com sucesso: {user.id} - {user.email}")
    return user


@router.post("/perfil/foto")
async def enviar_foto_perfil(
    request: Request,
    arquivo: UploadFile = File(...),
    db: Session = Depends(get_session),
):
    usuario = usuario_logado(request)
    ong = ong_logada(request)

    if not usuario and not ong:
        raise HTTPException(
            status_code=401,
            detail="Usuário não autenticado"
        )

    if not arquivo.content_type or not arquivo.content_type.startswith("image/"):
        raise HTTPException(
            status_code=400,
            detail="O arquivo precisa ser uma imagem."
        )

    extensao = Path(arquivo.filename or "").suffix.lower()

    extensoes_permitidas = {
        ".jpg",
        ".jpeg",
        ".png",
        ".webp",
    }

    if extensao not in extensoes_permitidas:
        raise HTTPException(
            status_code=400,
            detail="Formato de imagem não permitido."
        )

    nome_arquivo = f"{uuid4().hex}{extensao}"
    caminho = PERFIL_UPLOAD_DIR / nome_arquivo

    conteudo = await arquivo.read()

    if len(conteudo) > 5 * 1024 * 1024:
        raise HTTPException(
            status_code=400,
            detail="A imagem deve ter no máximo 5 MB."
        )

    with open(caminho, "wb") as f:
        f.write(conteudo)

    caminho_banco = f"/uploads/perfis/{nome_arquivo}"

    if usuario:
        user = db.get(User, usuario["id"])

        if not user:
            raise HTTPException(
                status_code=404,
                detail="Usuário não encontrado."
            )

        user.foto = caminho_banco
        db.add(user)

    else:
        ong_db = db.get(Ong, ong["id"])

        if not ong_db:
            raise HTTPException(
                status_code=404,
                detail="ONG não encontrada."
            )

        ong_db.foto = caminho_banco
        db.add(ong_db)

    db.commit()

    return {
        "mensagem": "Foto atualizada com sucesso.",
        "foto": caminho_banco,
    }