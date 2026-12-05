from typing import List

from fastapi import APIRouter, Depends, status

from ..dependencias import exigir_ong, exigir_usuario, obter_atividade_servico
from ..schemas import (
    AtividadeCreate,
    AtividadeRead,
    AtividadeUpdate,
    InscricaoAtividadeCreate,
    InscricaoAtividadeRead,
    MinhaAtividadeRead,
)
from ..servicos.atividade_servico import AtividadeServico

router = APIRouter(prefix="/api", tags=["Voluntariado"])


@router.post("/atividades", response_model=AtividadeRead, status_code=status.HTTP_201_CREATED)
def cadastrar_atividade(
    dados: AtividadeCreate,
    servico: AtividadeServico = Depends(obter_atividade_servico),
    ong: dict = Depends(exigir_ong),
):
    return servico.cadastrar(dados, ong)


@router.put("/atividades/{atividade_id}", response_model=AtividadeRead)
def editar_atividade(
    atividade_id: int,
    dados: AtividadeUpdate,
    servico: AtividadeServico = Depends(obter_atividade_servico),
    ong: dict = Depends(exigir_ong),
):
    return servico.editar(atividade_id, dados, ong)


@router.delete("/atividades/{atividade_id}", status_code=status.HTTP_204_NO_CONTENT)
def excluir_atividade(
    atividade_id: int,
    servico: AtividadeServico = Depends(obter_atividade_servico),
    ong: dict = Depends(exigir_ong),
):
    servico.excluir(atividade_id, ong)
    return None


@router.get("/atividades", response_model=List[AtividadeRead])
def listar_atividades(servico: AtividadeServico = Depends(obter_atividade_servico)):
    return servico.listar()


@router.get("/atividades/minhas", response_model=List[MinhaAtividadeRead])
def minhas_atividades_voluntario(
    servico: AtividadeServico = Depends(obter_atividade_servico),
    usuario: dict = Depends(exigir_usuario),
):
    return servico.minhas_do_voluntario(usuario)


@router.get("/atividades/minhas-ong", response_model=List[AtividadeRead])
def minhas_atividades_ong(
    servico: AtividadeServico = Depends(obter_atividade_servico),
    ong: dict = Depends(exigir_ong),
):
    return servico.listar_da_ong(ong)


@router.get("/atividades/{atividade_id}", response_model=AtividadeRead)
def detalhes_atividade(
    atividade_id: int,
    servico: AtividadeServico = Depends(obter_atividade_servico),
):
    return servico.detalhes(atividade_id)


@router.post(
    "/atividades/{atividade_id}/inscricao",
    response_model=InscricaoAtividadeRead,
    status_code=status.HTTP_201_CREATED,
)
def inscrever_voluntario(
    atividade_id: int,
    dados: InscricaoAtividadeCreate,
    servico: AtividadeServico = Depends(obter_atividade_servico),
    usuario: dict = Depends(exigir_usuario),
):
    return servico.inscrever(atividade_id, dados, usuario)


@router.get(
    "/atividades/{atividade_id}/inscricoes",
    response_model=List[InscricaoAtividadeRead],
)
def listar_inscricoes_atividade(
    atividade_id: int,
    servico: AtividadeServico = Depends(obter_atividade_servico),
    ong: dict = Depends(exigir_ong),
):
    return servico.listar_inscricoes(atividade_id, ong)


@router.put("/inscricoes-atividade/{inscricao_id}/status")
def alterar_status_inscricao_atividade(
    inscricao_id: int,
    status_novo: str,
    servico: AtividadeServico = Depends(obter_atividade_servico),
    ong: dict = Depends(exigir_ong),
):
    inscricao = servico.alterar_status_inscricao(inscricao_id, status_novo, ong)

    return {
        "mensagem": "Status atualizado com sucesso.",
        "status": inscricao.status,
    }
