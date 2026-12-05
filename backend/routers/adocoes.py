from typing import List

from fastapi import APIRouter, Depends

from ..dependencias import exigir_ong, exigir_usuario, obter_adocao_servico
from ..schemas import AdocaoRead, AdocaoSolicitar, SolicitacaoRead
from ..servicos.adocao_servico import AdocaoServico

router = APIRouter(prefix="/api", tags=["Adoções"])


@router.post("/animals/{animal_id}/adopt")
def solicitar_adocao(
    animal_id: int,
    dados: AdocaoSolicitar,
    servico: AdocaoServico = Depends(obter_adocao_servico),
    usuario: dict = Depends(exigir_usuario),
):
    servico.solicitar(animal_id, dados, usuario)
    return {"mensagem": "Solicitação enviada com sucesso!"}


@router.get("/adoptions/mine", response_model=List[AdocaoRead])
def minhas_adocoes(
    servico: AdocaoServico = Depends(obter_adocao_servico),
    usuario: dict = Depends(exigir_usuario),
):
    return servico.minhas(usuario)


@router.get("/adoptions/requests", response_model=List[SolicitacaoRead])
def solicitacoes_da_ong(
    servico: AdocaoServico = Depends(obter_adocao_servico),
    ong: dict = Depends(exigir_ong),
):
    return servico.solicitacoes_da_ong(ong)


@router.post("/adoptions/{adocao_id}/approve")
def aprovar_adocao(
    adocao_id: int,
    servico: AdocaoServico = Depends(obter_adocao_servico),
    ong: dict = Depends(exigir_ong),
):
    servico.aprovar(adocao_id, ong)
    return {"mensagem": "Solicitação aprovada"}


@router.post("/adoptions/{adocao_id}/reject")
def recusar_adocao(
    adocao_id: int,
    servico: AdocaoServico = Depends(obter_adocao_servico),
    ong: dict = Depends(exigir_ong),
):
    servico.recusar(adocao_id, ong)
    return {"mensagem": "Solicitação recusada"}
