from fastapi import APIRouter
from fastapi.testclient import TestClient
from sqlalchemy.pool import StaticPool
from sqlmodel import Session, SQLModel, create_engine
import pytest

from backend.database import get_session
from backend.main import app
from backend.routers import (
    adocoes,
    animais,
    atividades,
    autenticacao,
    doacoes,
    ongs,
    usuarios,
)


@pytest.fixture()
def client():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    SQLModel.metadata.create_all(engine)

    def get_session_teste():
        with Session(engine) as session:
            yield session

    app.dependency_overrides[get_session] = get_session_teste
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_cada_modulo_expoe_um_api_router():
    for modulo in (usuarios, autenticacao, ongs, animais, adocoes, atividades, doacoes):
        assert isinstance(modulo.router, APIRouter)


def test_openapi_agrupa_rotas_por_tag():
    tags = {
        tag
        for caminho in app.openapi()["paths"].values()
        for operacao in caminho.values()
        for tag in operacao.get("tags", [])
    }

    assert tags == {
        "Usuários",
        "Autenticação",
        "ONGs",
        "Animais",
        "Adoções",
        "Voluntariado",
        "Doações",
    }


def test_fluxo_basico_passando_por_todos_os_routers(client):
    # usuarios + autenticacao
    r = client.post(
        "/api/users",
        json={"nome": "Maria", "email": "maria@teste.com", "senha": "123456", "tipo": "adotante"},
    )
    assert r.status_code == 201
    token = client.post(
        "/api/auth/login", json={"email": "maria@teste.com", "senha": "123456"}
    ).json()["access_token"]
    auth = {"Authorization": f"Bearer {token}"}
    assert client.get("/api/auth/me", headers=auth).json()["autenticado"] is True

    # ongs
    r = client.post(
        "/api/ongs",
        json={
            "nome": "ONG Teste",
            "cnpj": "12.345.678/0001-99",
            "endereco": "Rua A",
            "contato": "84999999999",
            "senha": "123456",
        },
    )
    assert r.status_code == 201, r.text
    assert client.get("/api/ongs").status_code == 200
    assert client.get("/api/ongs/1").status_code == 200

    # animais, adoções, atividades
    assert client.get("/api/animals").status_code == 200
    assert client.get("/api/adoptions/mine", headers=auth).status_code == 200
    assert client.get("/api/atividades").status_code == 200

    # doações (usa QR code + base64)
    r = client.post("/api/doacoes", json={"ong_id": 1, "valor": 25.0})
    assert r.status_code == 201, r.text
    assert r.json()["qr_code_base64"].startswith("data:image/png;base64,")