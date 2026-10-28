from fastapi.testclient import TestClient
from backend.main import app

client = TestClient(app)


def test_ong_nao_autenticada_nao_lista_animais_privados():
    resposta = client.get("/api/animals?minha_ong=true")

    assert resposta.status_code == 401


def test_usuario_nao_autenticado_nao_consulta_solicitacoes():
    resposta = client.get("/api/adoptions/requests")

    assert resposta.status_code == 401


def test_usuario_nao_autenticado_nao_acessa_suas_atividades():
    resposta = client.get("/api/atividades/minhas")

    assert resposta.status_code == 401
