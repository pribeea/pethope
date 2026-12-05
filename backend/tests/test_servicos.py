"""Testes das regras de negócio direto nos serviços (sem HTTP)."""
import pytest
from sqlalchemy.pool import StaticPool
from sqlmodel import Session, SQLModel, create_engine

from backend.excecoes import AcessoNegado, Conflito, RequisicaoInvalida
from backend.repositorios.adocao_repositorio import AdocaoRepositorio
from backend.repositorios.animal_repositorio import AnimalRepositorio
from backend.repositorios.atividade_repositorio import AtividadeRepositorio
from backend.repositorios.inscricao_repositorio import InscricaoRepositorio
from backend.repositorios.ong_repositorio import OngRepositorio
from backend.repositorios.usuario_repositorio import UsuarioRepositorio
from backend.schemas import (
    AdocaoSolicitar,
    AnimalCreate,
    AtividadeCreate,
    InscricaoAtividadeCreate,
    OngCreate,
    UserCreate,
)
from backend.servicos.adocao_servico import AdocaoServico
from backend.servicos.animal_servico import AnimalServico
from backend.servicos.armazenamento import ArmazenamentoImagens
from backend.servicos.atividade_servico import AtividadeServico
from backend.servicos.ong_servico import OngServico
from backend.servicos.usuario_servico import UsuarioServico


DADOS_ADOCAO = AdocaoSolicitar(
    telefone="84999990000",
    endereco="Rua das Flores, 98",
    cpf="123.456.789-01",
    rg="1234567",
    motivo="Amo muito os animais",
)


@pytest.fixture()
def db():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    SQLModel.metadata.create_all(engine)
    with Session(engine) as sessao:
        yield sessao


@pytest.fixture()
def servicos(db, tmp_path):
    usuarios, ongs = UsuarioRepositorio(db), OngRepositorio(db)
    animais, adocoes = AnimalRepositorio(db), AdocaoRepositorio(db)
    imagens = ArmazenamentoImagens(tmp_path, "/uploads/teste")
    return {
        "usuario": UsuarioServico(usuarios, ongs, imagens),
        "ong": OngServico(ongs),
        "animal": AnimalServico(animais, ongs, adocoes, imagens),
        "adocao": AdocaoServico(adocoes, animais, usuarios),
        "atividade": AtividadeServico(
            AtividadeRepositorio(db), InscricaoRepositorio(db), ongs, usuarios
        ),
        "imagens": imagens,
    }


def _usuario(servicos, email, tipo="adotante"):
    user = servicos["usuario"].cadastrar(
        UserCreate(nome=email.split("@")[0], email=email, senha="123456", tipo=tipo)
    )
    return {"id": user.id, "nome": user.nome, "tipo": user.tipo}


def _ong(servicos, cnpj="11111111000111"):
    ong = servicos["ong"].cadastrar(
        OngCreate(nome="ONG", cnpj=cnpj, endereco="Rua", contato="84999", senha="123456")
    )
    return {"id": ong.id, "nome": ong.nome}


def _animal(servicos, ong):
    return servicos["animal"].cadastrar(
        AnimalCreate(
            nome="Rex", especie="Cachorro", raca="SRD", idade=2,
            unidade_idade="anos", sexo="Macho", descricao="Manso",
        ),
        ong,
    )


def test_email_duplicado_gera_conflito(servicos):
    _usuario(servicos, "ana@t.com")

    with pytest.raises(Conflito) as erro:
        _usuario(servicos, "ana@t.com")

    assert erro.value.status_code == 409


def test_senha_do_usuario_e_salva_com_hash(servicos, db):
    _usuario(servicos, "ana@t.com")

    user = UsuarioRepositorio(db).obter_por_email("ana@t.com")

    assert user.senha != "123456"


def test_ong_nao_altera_animal_de_outra_ong(servicos):
    dona = _ong(servicos, "11111111000111")
    outra = _ong(servicos, "22222222000122")
    animal = _animal(servicos, dona)

    with pytest.raises(AcessoNegado):
        servicos["animal"].excluir(animal.id, outra)


def test_aprovar_adocao_recusa_as_outras_pendentes(servicos, db):
    ong = _ong(servicos)
    animal = _animal(servicos, ong)
    ana = _usuario(servicos, "ana@t.com")
    bia = _usuario(servicos, "bia@t.com")
    dados = DADOS_ADOCAO
    servicos["adocao"].solicitar(animal.id, dados, ana)
    servicos["adocao"].solicitar(animal.id, dados, bia)

    servicos["adocao"].aprovar(1, ong)

    adocoes = AdocaoRepositorio(db)
    assert adocoes.obter_por_id(1).status == "Aprovada"
    assert adocoes.obter_por_id(2).status == "Recusada"
    assert AnimalRepositorio(db).obter_por_id(animal.id).status == "Adotado"


def test_nao_solicita_adocao_de_animal_indisponivel(servicos):
    ong = _ong(servicos)
    animal = _animal(servicos, ong)
    ana = _usuario(servicos, "ana@t.com")
    dados = DADOS_ADOCAO
    servicos["adocao"].solicitar(animal.id, dados, ana)
    servicos["adocao"].aprovar(1, ong)

    with pytest.raises(RequisicaoInvalida):
        servicos["adocao"].solicitar(animal.id, dados, _usuario(servicos, "bia@t.com"))


def test_inscricao_recusada_libera_a_vaga(servicos):
    ong = _ong(servicos)
    atividade = servicos["atividade"].cadastrar(
        AtividadeCreate(
            titulo="Feira", descricao="Feira de adoção", dias="Segunda",
            horario="08:00", detalhes=None, vagas=1,
        ),
        ong,
    )
    vera = _usuario(servicos, "vera@t.com", "voluntario")
    caio = _usuario(servicos, "caio@t.com", "voluntario")
    dados = InscricaoAtividadeCreate(telefone="84999990000", motivo="Quero ajudar")

    inscricao = servicos["atividade"].inscrever(atividade.id, dados, vera)

    with pytest.raises(RequisicaoInvalida):  # vaga única já ocupada
        servicos["atividade"].inscrever(atividade.id, dados, caio)

    servicos["atividade"].alterar_status_inscricao(inscricao.id, "Recusada", ong)

    assert servicos["atividade"].inscrever(atividade.id, dados, caio).status == "Pendente"


def test_armazenamento_rejeita_arquivo_que_nao_e_imagem(servicos):
    with pytest.raises(RequisicaoInvalida):
        servicos["imagens"].salvar("a.txt", "text/plain", b"x")


def test_armazenamento_grava_imagem_valida(servicos, tmp_path):
    caminho = servicos["imagens"].salvar("foto.PNG", "image/png", b"dados")

    assert caminho.startswith("/uploads/teste/")
    assert len(list(tmp_path.iterdir())) == 1