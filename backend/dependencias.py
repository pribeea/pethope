from typing import Optional

from fastapi import Depends, HTTPException, Request
from sqlmodel import Session

from .auth import payload_da_requisicao
from .config import PERFIL_UPLOAD_DIR, UPLOAD_DIR
from .database import get_session
from .repositorios.adocao_repositorio import AdocaoRepositorio
from .repositorios.animal_repositorio import AnimalRepositorio
from .repositorios.atividade_repositorio import AtividadeRepositorio
from .repositorios.doacao_repositorio import DoacaoRepositorio
from .repositorios.inscricao_repositorio import InscricaoRepositorio
from .repositorios.ong_repositorio import OngRepositorio
from .repositorios.usuario_repositorio import UsuarioRepositorio
from .servicos.adocao_servico import AdocaoServico
from .servicos.animal_servico import AnimalServico
from .servicos.armazenamento import ArmazenamentoImagens
from .servicos.atividade_servico import AtividadeServico
from .servicos.autenticacao_servico import AutenticacaoServico
from .servicos.doacao_servico import DoacaoServico
from .servicos.ong_servico import OngServico
from .servicos.usuario_servico import UsuarioServico


def usuario_logado(request: Request) -> Optional[dict]:
    payload = payload_da_requisicao(request)
    if payload and payload.get("tipo_sessao") == "usuario":
        return {
            "id": int(payload["sub"]),
            "nome": payload.get("nome"),
            "tipo": payload.get("tipo_usuario"),
        }
    return None


def ong_logada(request: Request) -> Optional[dict]:
    payload = payload_da_requisicao(request)
    if payload and payload.get("tipo_sessao") == "ong":
        return {
            "id": int(payload["sub"]),
            "nome": payload.get("nome"),
        }
    return None


def exigir_usuario(request: Request) -> dict:
    usuario = usuario_logado(request)
    if not usuario:
        raise HTTPException(status_code=401, detail="Usuário não autenticado")
    return usuario


def exigir_ong(request: Request) -> dict:
    ong = ong_logada(request)
    if not ong:
        raise HTTPException(status_code=401, detail="ONG não autenticada")
    return ong


# ================= INJEÇÃO DE DEPENDÊNCIAS (repositórios e serviços) =================
#
# Cada função monta um serviço com os repositórios de que ele precisa, todos
# compartilhando a mesma sessão do banco (get_session) durante a requisição.


imagens_animais = ArmazenamentoImagens(UPLOAD_DIR, "/uploads/animais")
imagens_perfil = ArmazenamentoImagens(
    PERFIL_UPLOAD_DIR, "/uploads/perfis", limite_bytes=5 * 1024 * 1024
)


def obter_usuario_servico(db: Session = Depends(get_session)) -> UsuarioServico:
    return UsuarioServico(UsuarioRepositorio(db), OngRepositorio(db), imagens_perfil)


def obter_autenticacao_servico(db: Session = Depends(get_session)) -> AutenticacaoServico:
    return AutenticacaoServico(UsuarioRepositorio(db), OngRepositorio(db))


def obter_ong_servico(db: Session = Depends(get_session)) -> OngServico:
    return OngServico(OngRepositorio(db))


def obter_animal_servico(db: Session = Depends(get_session)) -> AnimalServico:
    return AnimalServico(
        AnimalRepositorio(db),
        OngRepositorio(db),
        AdocaoRepositorio(db),
        imagens_animais,
    )


def obter_adocao_servico(db: Session = Depends(get_session)) -> AdocaoServico:
    return AdocaoServico(
        AdocaoRepositorio(db), AnimalRepositorio(db), UsuarioRepositorio(db)
    )


def obter_atividade_servico(db: Session = Depends(get_session)) -> AtividadeServico:
    return AtividadeServico(
        AtividadeRepositorio(db),
        InscricaoRepositorio(db),
        OngRepositorio(db),
        UsuarioRepositorio(db),
    )


def obter_doacao_servico(db: Session = Depends(get_session)) -> DoacaoServico:
    return DoacaoServico(DoacaoRepositorio(db), OngRepositorio(db))
