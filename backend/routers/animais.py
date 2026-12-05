from typing import List, Optional

from fastapi import APIRouter, Depends, File, Request, UploadFile, status

from ..dependencias import exigir_ong, obter_animal_servico, usuario_logado
from ..schemas import AnimalCreate, AnimalRead, AnimalUpdate
from ..servicos.animal_servico import AnimalServico

router = APIRouter(prefix="/api/animals", tags=["Animais"])


@router.post("", response_model=AnimalRead, status_code=status.HTTP_201_CREATED)
def cadastrar_animal(
    dados: AnimalCreate,
    servico: AnimalServico = Depends(obter_animal_servico),
    ong: dict = Depends(exigir_ong),
):
    return servico.cadastrar(dados, ong)


@router.get("", response_model=List[AnimalRead])
def listar_animais(
    request: Request,
    status_filtro: Optional[str] = None,
    ong_id: Optional[int] = None,
    minha_ong: bool = False,
    servico: AnimalServico = Depends(obter_animal_servico),
):
    ong = exigir_ong(request) if minha_ong else None
    usuario = None if minha_ong else usuario_logado(request)

    return servico.listar(status_filtro, ong_id, ong, usuario)


@router.get("/{animal_id}", response_model=AnimalRead)
def detalhes_animal(
    animal_id: int,
    servico: AnimalServico = Depends(obter_animal_servico),
):
    return servico.detalhes(animal_id)


@router.put("/{animal_id}", response_model=AnimalRead)
def editar_animal(
    animal_id: int,
    dados: AnimalUpdate,
    servico: AnimalServico = Depends(obter_animal_servico),
    ong: dict = Depends(exigir_ong),
):
    return servico.editar(animal_id, dados, ong)


@router.post("/{animal_id}/foto", response_model=AnimalRead)
async def atualizar_foto_animal(
    animal_id: int,
    foto: UploadFile = File(...),
    servico: AnimalServico = Depends(obter_animal_servico),
    ong: dict = Depends(exigir_ong),
):
    conteudo = await foto.read()
    return servico.atualizar_foto(
        animal_id, ong, foto.filename, foto.content_type, conteudo
    )


@router.delete("/{animal_id}", status_code=status.HTTP_204_NO_CONTENT)
def excluir_animal(
    animal_id: int,
    servico: AnimalServico = Depends(obter_animal_servico),
    ong: dict = Depends(exigir_ong),
):
    servico.excluir(animal_id, ong)
    return None
