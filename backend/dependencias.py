from typing import Optional

from fastapi import HTTPException, Request

from .auth import payload_da_requisicao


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