from typing import List

from fastapi import APIRouter, Depends, status

from ..dependencias import obter_autenticacao_servico, obter_ong_servico
from ..schemas import LoginOng, OngCreate, OngRead
from ..servicos.autenticacao_servico import AutenticacaoServico
from ..servicos.ong_servico import OngServico

router = APIRouter(prefix="/api/ongs", tags=["ONGs"])


@router.post("", response_model=OngRead, status_code=status.HTTP_201_CREATED)
def cadastrar_ong(
    dados: OngCreate,
    servico: OngServico = Depends(obter_ong_servico),
):
    return servico.cadastrar(dados)


@router.get("", response_model=List[OngRead])
def listar_ongs(servico: OngServico = Depends(obter_ong_servico)):
    """Lista pública de todas as ONGs cadastradas (usada por adotantes/voluntários)."""
    return servico.listar()


@router.get("/{ong_id}", response_model=OngRead)
def detalhes_ong(ong_id: int, servico: OngServico = Depends(obter_ong_servico)):
    """Detalhes públicos de uma ONG específica."""
    return servico.detalhes(ong_id)


@router.post("/login")
def login_ong(
    dados: LoginOng,
    servico: AutenticacaoServico = Depends(obter_autenticacao_servico),
):
    return servico.login_ong(dados.cnpj, dados.senha)
