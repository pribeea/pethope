from typing import List

from fastapi import APIRouter, Depends, Request, status

from ..dependencias import (
    exigir_ong,
    exigir_usuario,
    obter_doacao_servico,
    usuario_logado,
)
from ..schemas import DoacaoConfirmarResponse, DoacaoCreate, DoacaoRead
from ..servicos.doacao_servico import DoacaoServico

router = APIRouter(prefix="/api/doacoes", tags=["Doações"])


@router.post("", response_model=DoacaoRead, status_code=status.HTTP_201_CREATED)
def criar_doacao(
    dados: DoacaoCreate,
    request: Request,
    servico: DoacaoServico = Depends(obter_doacao_servico),
):
    """Inicia uma doação: qualquer pessoa pode doar, logada ou não."""
    return servico.criar(dados, usuario_logado(request))


@router.get("/minhas", response_model=List[DoacaoRead])
def minhas_doacoes(
    servico: DoacaoServico = Depends(obter_doacao_servico),
    usuario: dict = Depends(exigir_usuario),
):
    return servico.minhas(usuario)


@router.get("/recebidas", response_model=List[DoacaoRead])
def doacoes_recebidas(
    servico: DoacaoServico = Depends(obter_doacao_servico),
    ong: dict = Depends(exigir_ong),
):
    return servico.recebidas(ong)


@router.get("/{doacao_id}", response_model=DoacaoRead)
def detalhes_doacao(
    doacao_id: int,
    servico: DoacaoServico = Depends(obter_doacao_servico),
):
    """Público: permite reabrir a página de pagamento a partir do link gerado."""
    return servico.detalhes(doacao_id)


@router.post("/{doacao_id}/confirmar", response_model=DoacaoConfirmarResponse)
def confirmar_doacao(
    doacao_id: int,
    servico: DoacaoServico = Depends(obter_doacao_servico),
):
    """Simula a confirmação do pagamento (não há gateway real integrado)."""
    return servico.confirmar(doacao_id)
