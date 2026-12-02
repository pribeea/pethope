import logging
from typing import List, Optional
from uuid import uuid4
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Request, status, UploadFile, File
from sqlmodel import Session, select

from ..config import UPLOAD_DIR
from ..database import get_session
from ..dependencias import exigir_ong, usuario_logado
from ..models import Adocao, Animal, Ong
from ..schemas import (
    AnimalCreate, AnimalRead, AnimalUpdate,
)

logger = logging.getLogger(__name__)


router = APIRouter(prefix="/api/animals", tags=["Animais"])


@router.post("", response_model=AnimalRead, status_code=status.HTTP_201_CREATED)
def cadastrar_animal(
    dados: AnimalCreate,
    request: Request,
    db: Session = Depends(get_session),
    ong: dict = Depends(exigir_ong),
):
    logger.info(f"Tentativa de cadastro de animal pela ONG: {ong['id']}")
    
    animal = Animal(
        nome=dados.nome,
        especie=dados.especie,
        raca=dados.raca,
        idade=dados.idade,
        unidade_idade=dados.unidade_idade,
        sexo=dados.sexo,
        descricao=dados.descricao,
        status="Disponível",
        ong_id=ong["id"],
    )
    db.add(animal)
    db.commit()
    db.refresh(animal)
    
    logger.info(f"Animal cadastrado com sucesso: {animal.id} - {animal.nome}")
    return animal


@router.get("", response_model=List[AnimalRead])
def listar_animais(
    request: Request,
    status_filtro: Optional[str] = None,
    ong_id: Optional[int] = None,
    minha_ong: bool = False,
    db: Session = Depends(get_session),
):
    query = select(Animal)

    # ================= FILTRO POR ONG =================

    if minha_ong:
        ong = exigir_ong(request)

        query = query.where(
            Animal.ong_id == ong["id"]
        )

        logger.info(
            f"Listando animais da ONG: {ong['id']}"
        )

    elif ong_id is not None:

        query = query.where(
            Animal.ong_id == ong_id
        )

        logger.info(
            f"Listando animais da ONG {ong_id}"
        )

    # ================= FILTRO POR STATUS =================

    if status_filtro:
        query = query.where(
            Animal.status == status_filtro
        )

    animais = db.exec(query).all()

    # ================= SOLICITAÇÕES PENDENTES =================

    if not minha_ong:

        usuario = usuario_logado(request)

        if usuario:

            ids_pendentes = set(
                db.exec(
                    select(Adocao.animal_id).where(
                        Adocao.usuario_id == usuario["id"],
                        Adocao.status == "Pendente",
                    )
                ).all()
            )

            if ids_pendentes:
                animais = [
                    animal
                    for animal in animais
                    if animal.id not in ids_pendentes
                ]

    # ================= MONTAR RESPOSTA =================

    resultado = []

    for animal in animais:

        ong = db.get(
            Ong,
            animal.ong_id
        )

        if not ong:
            continue

        resultado.append(
            AnimalRead(
                id=animal.id,
                nome=animal.nome,
                especie=animal.especie,
                raca=animal.raca,
                idade=animal.idade,
                sexo=animal.sexo,
                descricao=animal.descricao,
                status=animal.status,
                ong_id=animal.ong_id,
                ong_nome=ong.nome,
                foto=animal.foto,
            )
        )

    return resultado

@router.get("/{animal_id}", response_model=AnimalRead)
def detalhes_animal(animal_id: int, db: Session = Depends(get_session)):
    animal = db.get(Animal, animal_id)
    if not animal:
        logger.warning(f"Animal não encontrado: {animal_id}")
        raise HTTPException(status_code=404, detail="Animal não encontrado")
    return animal


@router.put("/{animal_id}", response_model=AnimalRead)
def editar_animal(
    animal_id: int,
    dados: AnimalUpdate,
    db: Session = Depends(get_session),
    ong: dict = Depends(exigir_ong),
):
    logger.info(f"Tentativa de editar animal {animal_id} pela ONG: {ong['id']}")
    
    animal = db.get(Animal, animal_id)
    if not animal:
        logger.warning(f"Animal não encontrado para edição: {animal_id}")
        raise HTTPException(status_code=404, detail="Animal não encontrado")
    if animal.ong_id != ong["id"]:
        logger.warning(f"Tentativa de editar animal de outra ONG: {animal_id}")
        raise HTTPException(status_code=403, detail="Animal não pertence à sua ONG")

    for campo, valor in dados.model_dump(exclude_unset=True).items():
        setattr(animal, campo, valor)

    db.add(animal)
    db.commit()
    db.refresh(animal)
    
    logger.info(f"Animal editado com sucesso: {animal_id}")
    return animal

@router.post("/{animal_id}/foto", response_model=AnimalRead)
async def atualizar_foto_animal(
    animal_id: int,
    foto: UploadFile = File(...),
    db: Session = Depends(get_session),
    ong: dict = Depends(exigir_ong),
):
    logger.info(
        f"Tentativa de atualizar foto do animal {animal_id} "
        f"pela ONG: {ong['id']}"
    )

    animal = db.get(Animal, animal_id)

    if not animal:
        raise HTTPException(
            status_code=404,
            detail="Animal não encontrado"
        )

    if animal.ong_id != ong["id"]:
        raise HTTPException(
            status_code=403,
            detail="Animal não pertence à sua ONG"
        )

    if not foto.content_type or not foto.content_type.startswith("image/"):
        raise HTTPException(
            status_code=400,
            detail="O arquivo enviado deve ser uma imagem"
        )

    extensoes_permitidas = {".jpg", ".jpeg", ".png", ".webp"}
    extensao = Path(foto.filename or "").suffix.lower()

    if extensao not in extensoes_permitidas:
        raise HTTPException(
            status_code=400,
            detail="Formato de imagem não permitido. Use JPG, JPEG, PNG ou WEBP."
        )

    novo_nome = f"{uuid4().hex}{extensao}"
    caminho_novo = UPLOAD_DIR / novo_nome

    conteudo = await foto.read()

    with open(caminho_novo, "wb") as arquivo:
        arquivo.write(conteudo)

    foto_antiga = animal.foto
    animal.foto = f"/uploads/animais/{novo_nome}"

    db.add(animal)
    db.commit()
    db.refresh(animal)

    if foto_antiga:
        caminho_antigo = Path(foto_antiga.lstrip("/"))

        if caminho_antigo.exists():
            try:
                caminho_antigo.unlink()
            except Exception as erro:
                logger.warning(
                    f"Não foi possível excluir a foto antiga: {erro}"
                )

    logger.info(f"Foto do animal {animal_id} atualizada com sucesso")
    return animal

@router.delete("/{animal_id}", status_code=status.HTTP_204_NO_CONTENT)
def excluir_animal(
    animal_id: int,
    db: Session = Depends(get_session),
    ong: dict = Depends(exigir_ong),
):
    logger.info(f"Tentativa de excluir animal {animal_id} pela ONG: {ong['id']}")
    
    animal = db.get(Animal, animal_id)
    if not animal:
        logger.warning(f"Animal não encontrado para exclusão: {animal_id}")
        raise HTTPException(status_code=404, detail="Animal não encontrado")
    if animal.ong_id != ong["id"]:
        logger.warning(f"Tentativa de excluir animal de outra ONG: {animal_id}")
        raise HTTPException(status_code=403, detail="Animal não pertence à sua ONG")

    db.delete(animal)
    db.commit()
    logger.info(f"Animal excluído com sucesso: {animal_id}")
    return None