import logging

from fastapi import APIRouter, Depends, Request

from ..dependencias import obter_autenticacao_servico, ong_logada, usuario_logado
from ..schemas import LoginUsuario, MeResponse
from ..servicos.autenticacao_servico import AutenticacaoServico

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/auth", tags=["Autenticação"])


@router.post("/login")
def login_usuario(
    dados: LoginUsuario,
    servico: AutenticacaoServico = Depends(obter_autenticacao_servico),
):
    return servico.login_usuario(dados.email, dados.senha)


@router.post("/logout")
def logout(request: Request):
    usuario = usuario_logado(request)
    ong = ong_logada(request)
    logger.info(
        f"Logout realizado: user_id={usuario['id'] if usuario else None}, "
        f"ong_id={ong['id'] if ong else None}"
    )
    return {"ok": True}


@router.get("/me", response_model=MeResponse)
def me(
    request: Request,
    servico: AutenticacaoServico = Depends(obter_autenticacao_servico),
):
    return servico.identificar_sessao(usuario_logado(request), ong_logada(request))
