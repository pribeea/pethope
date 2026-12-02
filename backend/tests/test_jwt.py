from datetime import datetime, timedelta, timezone

import jwt
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.pool import StaticPool
from sqlmodel import Session, SQLModel, create_engine
from werkzeug.security import generate_password_hash

from backend import auth
from backend.database import get_session
from backend.main import app
from backend.models import Ong, User


@pytest.fixture()
def client():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    SQLModel.metadata.create_all(engine)

    with Session(engine) as db:
        db.add(
            User(
                nome="Maria",
                email="maria@teste.com",
                senha=generate_password_hash("123456"),
                tipo="adotante",
            )
        )
        db.add(
            Ong(
                nome="ONG Teste",
                cnpj="12345678000199",
                senha=generate_password_hash("123456"),
            )
        )
        db.commit()

    def get_session_teste():
        with Session(engine) as session:
            yield session

    app.dependency_overrides[get_session] = get_session_teste
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_login_usuario_retorna_jwt_valido(client):
    resposta = client.post(
        "/api/auth/login", json={"email": "maria@teste.com", "senha": "123456"}
    )

    assert resposta.status_code == 200
    dados = resposta.json()
    assert dados["token_type"] == "bearer"

    payload = jwt.decode(
        dados["access_token"], auth.JWT_SECRET_KEY, algorithms=[auth.JWT_ALGORITHM]
    )
    assert payload["tipo_sessao"] == "usuario"
    assert payload["tipo_usuario"] == "adotante"
    assert "exp" in payload


def test_login_com_senha_errada_retorna_401(client):
    resposta = client.post(
        "/api/auth/login", json={"email": "maria@teste.com", "senha": "errada"}
    )

    assert resposta.status_code == 401
    assert "access_token" not in resposta.json()


def test_me_com_token_valido_autentica(client):
    token = client.post(
        "/api/auth/login", json={"email": "maria@teste.com", "senha": "123456"}
    ).json()["access_token"]

    resposta = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})

    assert resposta.status_code == 200
    assert resposta.json()["autenticado"] is True
    assert resposta.json()["tipo_sessao"] == "usuario"


def test_rota_protegida_sem_token_retorna_401(client):
    assert client.get("/api/adoptions/requests").status_code == 401


def test_rota_protegida_com_token_invalido_retorna_401(client):
    resposta = client.get(
        "/api/atividades/minhas", headers={"Authorization": "Bearer token.invalido.aqui"}
    )

    assert resposta.status_code == 401


def test_token_expirado_e_rejeitado(client):
    expirado = jwt.encode(
        {
            "sub": "1",
            "nome": "Maria",
            "tipo_sessao": "usuario",
            "tipo_usuario": "adotante",
            "exp": datetime.now(timezone.utc) - timedelta(minutes=1),
        },
        auth.JWT_SECRET_KEY,
        algorithm=auth.JWT_ALGORITHM,
    )

    resposta = client.get(
        "/api/atividades/minhas", headers={"Authorization": f"Bearer {expirado}"}
    )

    assert resposta.status_code == 401


def test_token_assinado_com_outra_chave_e_rejeitado(client):
    falso = jwt.encode(
        {
            "sub": "1",
            "nome": "Hacker",
            "tipo_sessao": "ong",
            "exp": datetime.now(timezone.utc) + timedelta(minutes=5),
        },
        "outra-chave-qualquer-com-32-bytes-ok!",
        algorithm=auth.JWT_ALGORITHM,
    )

    resposta = client.get(
        "/api/animals?minha_ong=true", headers={"Authorization": f"Bearer {falso}"}
    )

    assert resposta.status_code == 401


def test_login_ong_retorna_jwt_e_libera_rota_da_ong(client):
    resposta = client.post(
        "/api/ongs/login", json={"cnpj": "12.345.678/0001-99", "senha": "123456"}
    )

    assert resposta.status_code == 200
    token = resposta.json()["access_token"]

    lista = client.get(
        "/api/animals?minha_ong=true", headers={"Authorization": f"Bearer {token}"}
    )
    assert lista.status_code == 200


def test_token_de_usuario_nao_acessa_rota_de_ong(client):
    token = client.post(
        "/api/auth/login", json={"email": "maria@teste.com", "senha": "123456"}
    ).json()["access_token"]

    resposta = client.get(
        "/api/animals?minha_ong=true", headers={"Authorization": f"Bearer {token}"}
    )

    assert resposta.status_code == 401
