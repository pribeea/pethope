import logging
from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session, select
from werkzeug.security import check_password_hash, generate_password_hash

from ..auth import criar_token
from ..database import get_session
from ..models import Ong
from ..schemas import (
    LoginOng, OngCreate, OngRead,
)

logger = logging.getLogger(__name__)


def limpar_cnpj(cnpj: str) -> str:
    return cnpj.replace(".", "").replace("/", "").replace("-", "").strip()


router = APIRouter(prefix="/api/ongs", tags=["ONGs"])


@router.post("", response_model=OngRead, status_code=status.HTTP_201_CREATED)
def cadastrar_ong(dados: OngCreate, db: Session = Depends(get_session)):
    logger.info(f"Tentativa de cadastro de ONG: {dados.cnpj}")
    
    existente = db.exec(select(Ong).where(Ong.cnpj == dados.cnpj)).first()
    if existente:
        logger.warning(f"Tentativa de cadastro com CNPJ já existente: {dados.cnpj}")
        raise HTTPException(status_code=409, detail="CNPJ já cadastrado")

    ong = Ong(
        nome=dados.nome,
        cnpj=dados.cnpj,
        endereco=dados.endereco,
        contato=dados.contato,
        senha=generate_password_hash(dados.senha),
    )
    db.add(ong)
    db.commit()
    db.refresh(ong)
    
    logger.info(f"ONG cadastrada com sucesso: {ong.id} - {ong.cnpj}")
    return ong


@router.get("", response_model=List[OngRead])
def listar_ongs(db: Session = Depends(get_session)):
    """Lista pública de todas as ONGs cadastradas (usada por adotantes/voluntários)."""
    logger.info("Listando ONGs cadastradas")
    ongs = db.exec(select(Ong)).all()
    return ongs


@router.get("/{ong_id}", response_model=OngRead)
def detalhes_ong(ong_id: int, db: Session = Depends(get_session)):
    """Detalhes públicos de uma ONG específica."""
    ong = db.get(Ong, ong_id)
    if not ong:
        logger.warning(f"ONG não encontrada: {ong_id}")
        raise HTTPException(status_code=404, detail="ONG não encontrada")
    return ong


@router.post("/login")
def login_ong(dados: LoginOng, db: Session = Depends(get_session)):
    cnpj = limpar_cnpj(dados.cnpj)
    logger.info(f"Tentativa de login ONG: {cnpj}")
    
    ong = db.exec(select(Ong).where(Ong.cnpj == cnpj)).first()

    if ong and check_password_hash(ong.senha, dados.senha):
        token = criar_token(ong.id, ong.nome, tipo_sessao="ong")
        logger.info(f"Login ONG bem-sucedido: {ong.id} - {ong.nome}")
        return {
            "ok": True,
            "nome": ong.nome,
            "access_token": token,
            "token_type": "bearer",
        }

    logger.warning(f"Tentativa de login ONG falhou: {cnpj}")
    raise HTTPException(status_code=401, detail="CNPJ ou senha inválidos")