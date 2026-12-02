import logging
from datetime import date
from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select

from ..database import get_session
from ..dependencias import exigir_ong, exigir_usuario
from ..models import Adocao, Animal, FormularioAdocao, User
from ..schemas import (
    AdocaoRead, AdocaoSolicitar, SolicitacaoRead,
)

logger = logging.getLogger(__name__)


router = APIRouter(prefix="/api", tags=["Adoções"])


@router.post("/animals/{animal_id}/adopt")
def solicitar_adocao(
    animal_id: int,
    dados: AdocaoSolicitar,
    db: Session = Depends(get_session),
    usuario: dict = Depends(exigir_usuario),
):
    logger.info(f"Tentativa de solicitar adoção do animal {animal_id} pelo usuário: {usuario['id']}")
    
    animal = db.get(Animal, animal_id)
    if not animal:
        logger.warning(f"Animal não encontrado para adoção: {animal_id}")
        raise HTTPException(status_code=404, detail="Animal não encontrado")
    
    if animal.status != "Disponível":
        logger.warning(f"Tentativa de adotar animal não disponível: {animal_id}")
        raise HTTPException(status_code=400, detail="Animal não está disponível para adoção")

    ja_pendente = db.exec(
        select(Adocao).where(
            Adocao.animal_id == animal_id,
            Adocao.usuario_id == usuario["id"],
            Adocao.status == "Pendente",
        )
    ).first()
    if ja_pendente:
        logger.warning(f"Usuário {usuario['id']} já tem solicitação pendente para o animal {animal_id}")
        raise HTTPException(status_code=400, detail="Você já tem uma solicitação pendente para este animal")

    nova_adocao = Adocao(
        usuario_id=usuario["id"],
        animal_id=animal_id,
        data=date.today(),
        status="Pendente",
    )
    db.add(nova_adocao)
    db.commit()
    db.refresh(nova_adocao)

    formulario = FormularioAdocao(
        adocao_id=nova_adocao.id,
        telefone=dados.telefone,
        endereco=dados.endereco,
        cpf=dados.cpf,
        rg=dados.rg,
        motivo=dados.motivo,
    )
    db.add(formulario)
    db.commit()

    logger.info(f"Solicitação de adoção criada: {nova_adocao.id}")
    return {"mensagem": "Solicitação enviada com sucesso!"}


@router.get("/adoptions/mine", response_model=List[AdocaoRead])
def minhas_adocoes(
    db: Session = Depends(get_session),
    usuario: dict = Depends(exigir_usuario),
):
    logger.info(f"Listando adoções do usuário: {usuario['id']}")
    
    # Buscar adoções com os animais em uma única query
    adocoes = db.exec(
        select(Adocao).where(Adocao.usuario_id == usuario["id"])
    ).all()

    resultado = []
    for adocao in adocoes:
        animal = db.get(Animal, adocao.animal_id)
        if animal:
            resultado.append(
                AdocaoRead(id=adocao.id, animal=animal, status=adocao.status, data=adocao.data)
            )
    
    return resultado


@router.get("/adoptions/requests", response_model=List[SolicitacaoRead])
def solicitacoes_da_ong(
    db: Session = Depends(get_session),
    ong: dict = Depends(exigir_ong),
):
    logger.info(f"Listando solicitações da ONG: {ong['id']}")
    
    # Buscar todas as adoções com animais e usuários
    solicitacoes = db.exec(select(Adocao)).all()

    resultado = []
    for s in solicitacoes:
        animal = db.get(Animal, s.animal_id)
        if not animal or animal.ong_id != ong["id"]:
            continue
        usuario = db.get(User, s.usuario_id)
        if usuario:
            formulario = db.exec(
                select(FormularioAdocao).where(FormularioAdocao.adocao_id == s.id)
            ).first()
            resultado.append(
                SolicitacaoRead(
                    id=s.id,
                    animal=animal,
                    usuario=usuario,
                    status=s.status,
                    formulario=formulario,
                )
            )
    
    return resultado


@router.post("/adoptions/{adocao_id}/approve")
def aprovar_adocao(
    adocao_id: int,
    db: Session = Depends(get_session),
    ong: dict = Depends(exigir_ong),
):
    logger.info(f"Tentativa de aprovar adoção {adocao_id} pela ONG: {ong['id']}")
    
    adocao = db.get(Adocao, adocao_id)
    if not adocao:
        logger.warning(f"Solicitação não encontrada: {adocao_id}")
        raise HTTPException(status_code=404, detail="Solicitação não encontrada")

    animal = db.get(Animal, adocao.animal_id)
    if animal.ong_id != ong["id"]:
        logger.warning(f"Tentativa de aprovar solicitação de outra ONG: {adocao_id}")
        raise HTTPException(status_code=403, detail="Solicitação não pertence à sua ONG")

    if adocao.status != "Pendente":
        logger.warning(f"Tentativa de aprovar solicitação já processada: {adocao_id}")
        raise HTTPException(status_code=400, detail="Solicitação já foi processada")

    adocao.status = "Aprovada"
    animal.status = "Adotado"
    db.add(adocao)
    db.add(animal)

    outras_pendentes = db.exec(
        select(Adocao).where(
            Adocao.animal_id == animal.id,
            Adocao.id != adocao.id,
            Adocao.status == "Pendente",
        )
    ).all()
    for outra in outras_pendentes:
        outra.status = "Recusada"
        db.add(outra)
    if outras_pendentes:
        logger.info(
            f"{len(outras_pendentes)} outra(s) solicitação(ões) pendente(s) do animal {animal.id} "
            f"recusada(s) automaticamente após aprovação de {adocao.id}"
        )
    db.commit()

    logger.info(f"Adoção aprovada: {adocao_id}")
    return {"mensagem": "Solicitação aprovada"}


@router.post("/adoptions/{adocao_id}/reject")
def recusar_adocao(
    adocao_id: int,
    db: Session = Depends(get_session),
    ong: dict = Depends(exigir_ong),
):
    logger.info(f"Tentativa de recusar adoção {adocao_id} pela ONG: {ong['id']}")
    
    adocao = db.get(Adocao, adocao_id)
    if not adocao:
        logger.warning(f"Solicitação não encontrada: {adocao_id}")
        raise HTTPException(status_code=404, detail="Solicitação não encontrada")

    animal = db.get(Animal, adocao.animal_id)
    if animal.ong_id != ong["id"]:
        logger.warning(f"Tentativa de recusar solicitação de outra ONG: {adocao_id}")
        raise HTTPException(status_code=403, detail="Solicitação não pertence à sua ONG")

    if adocao.status != "Pendente":
        logger.warning(f"Tentativa de recusar solicitação já processada: {adocao_id}")
        raise HTTPException(status_code=400, detail="Solicitação já foi processada")

    adocao.status = "Recusada"
    animal.status = "Disponível"
    db.add(adocao)
    db.add(animal)
    db.commit()

    logger.info(f"Adoção recusada: {adocao_id}")
    return {"mensagem": "Solicitação recusada"}