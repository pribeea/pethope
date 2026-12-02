import os
from datetime import datetime, timedelta, timezone
from typing import Optional

import jwt
from fastapi import Request

# Em produção, defina JWT_SECRET_KEY como variável de ambiente.
JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "pethope-jwt-secret-troque-em-producao")
JWT_ALGORITHM = "HS256"
JWT_EXPIRE_MINUTES = int(os.getenv("JWT_EXPIRE_MINUTES", "60"))


def criar_token(
    sujeito_id: int,
    nome: str,
    tipo_sessao: str,
    tipo_usuario: Optional[str] = None,
) -> str:
    """Gera um JWT assinado.

    tipo_sessao: "usuario" (adotante/voluntário) ou "ong".
    """
    agora = datetime.now(timezone.utc)
    payload = {
        "sub": str(sujeito_id),  # o padrão JWT exige que "sub" seja string
        "nome": nome,
        "tipo_sessao": tipo_sessao,
        "tipo_usuario": tipo_usuario,
        "iat": agora,
        "exp": agora + timedelta(minutes=JWT_EXPIRE_MINUTES),
    }
    return jwt.encode(payload, JWT_SECRET_KEY, algorithm=JWT_ALGORITHM)


def decodificar_token(token: str) -> Optional[dict]:
    """Retorna o payload se o token for válido; None se for inválido ou expirado."""
    try:
        return jwt.decode(token, JWT_SECRET_KEY, algorithms=[JWT_ALGORITHM])
    except jwt.PyJWTError:
        return None


def extrair_token(request: Request) -> Optional[str]:
    """Lê o token do header 'Authorization: Bearer <token>'."""
    cabecalho = request.headers.get("Authorization", "")
    partes = cabecalho.split()
    if len(partes) == 2 and partes[0].lower() == "bearer":
        return partes[1]
    return None


def payload_da_requisicao(request: Request) -> Optional[dict]:
    token = extrair_token(request)
    if not token:
        return None
    return decodificar_token(token)
