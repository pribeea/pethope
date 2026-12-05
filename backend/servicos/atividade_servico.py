import logging
from typing import List, Optional

from ..excecoes import AcessoNegado, NaoEncontrado, RequisicaoInvalida
from ..models import Atividade, InscricaoAtividade
from ..repositorios.atividade_repositorio import AtividadeRepositorio
from ..repositorios.inscricao_repositorio import InscricaoRepositorio
from ..repositorios.ong_repositorio import OngRepositorio
from ..repositorios.usuario_repositorio import UsuarioRepositorio
from ..schemas import (
    AtividadeCreate,
    AtividadeRead,
    AtividadeUpdate,
    InscricaoAtividadeCreate,
    InscricaoAtividadeRead,
    MinhaAtividadeRead,
)

logger = logging.getLogger(__name__)

STATUS_INSCRICAO_VALIDOS = ("Pendente", "Aprovada", "Recusada")


class AtividadeServico:
    def __init__(
        self,
        atividades: AtividadeRepositorio,
        inscricoes: InscricaoRepositorio,
        ongs: OngRepositorio,
        usuarios: UsuarioRepositorio,
    ):
        self.atividades = atividades
        self.inscricoes = inscricoes
        self.ongs = ongs
        self.usuarios = usuarios

    @staticmethod
    def _montar_read(
        atividade: Atividade,
        ong_nome: str,
        ong_endereco: Optional[str] = None,
        ong_contato: Optional[str] = None,
    ) -> AtividadeRead:
        return AtividadeRead(
            id=atividade.id,
            titulo=atividade.titulo,
            descricao=atividade.descricao,
            dias=atividade.dias,
            horario=atividade.horario,
            detalhes=atividade.detalhes,
            vagas=atividade.vagas,
            ong_id=atividade.ong_id,
            ong_nome=ong_nome,
            ong_endereco=ong_endereco,
            ong_contato=ong_contato,
        )

    # ================= ATIVIDADES (ONG) =================

    def cadastrar(self, dados: AtividadeCreate, ong: dict) -> AtividadeRead:
        logger.info(f"ONG {ong['id']} tentando cadastrar atividade")

        atividade = Atividade(
            titulo=dados.titulo,
            descricao=dados.descricao,
            dias=dados.dias,
            horario=dados.horario,
            detalhes=dados.detalhes,
            vagas=dados.vagas,
            ong_id=ong["id"],
        )
        atividade = self.atividades.salvar(atividade)

        logger.info(f"Atividade cadastrada: {atividade.id}")
        return self._montar_read(atividade, ong["nome"])

    def editar(self, atividade_id: int, dados: AtividadeUpdate, ong: dict) -> AtividadeRead:
        logger.info(f"ONG {ong['id']} tentando editar a atividade {atividade_id}")

        atividade = self.atividades.obter_por_id(atividade_id)
        if not atividade:
            raise NaoEncontrado("Atividade não encontrada.")

        if atividade.ong_id != ong["id"]:
            logger.warning(
                f"ONG {ong['id']} tentou editar a atividade {atividade_id} de outra ONG."
            )
            raise AcessoNegado("Você não pode editar esta atividade.")

        for campo, valor in dados.model_dump(exclude_unset=True).items():
            setattr(atividade, campo, valor)

        atividade = self.atividades.salvar(atividade)

        logger.info(f"Atividade {atividade_id} editada com sucesso pela ONG {ong['id']}")
        return self._montar_read(atividade, ong["nome"])

    def excluir(self, atividade_id: int, ong: dict) -> None:
        logger.info(f"Tentativa de excluir atividade {atividade_id} pela ONG: {ong['id']}")

        atividade = self.atividades.obter_por_id(atividade_id)
        if not atividade:
            raise NaoEncontrado("Atividade não encontrada")

        if atividade.ong_id != ong["id"]:
            raise AcessoNegado("Atividade não pertence à sua ONG")

        # Regra: excluir a atividade também exclui as inscrições dela.
        self.atividades.excluir_com_inscricoes(atividade)
        logger.info(f"Atividade {atividade_id} excluída com sucesso")

    # ================= CONSULTAS =================

    def listar(self) -> List[AtividadeRead]:
        logger.info("Listando atividades de voluntariado")

        resultado = []
        for atividade in self.atividades.listar():
            ong = self.ongs.obter_por_id(atividade.ong_id)
            if not ong:
                continue
            resultado.append(self._montar_read(atividade, ong.nome))

        return resultado

    def listar_da_ong(self, ong: dict) -> List[AtividadeRead]:
        return [
            self._montar_read(atividade, ong["nome"])
            for atividade in self.atividades.listar_por_ong(ong["id"])
        ]

    def detalhes(self, atividade_id: int) -> AtividadeRead:
        atividade = self.atividades.obter_por_id(atividade_id)
        if not atividade:
            raise NaoEncontrado("Atividade não encontrada")

        ong = self.ongs.obter_por_id(atividade.ong_id)
        if not ong:
            raise NaoEncontrado("ONG da atividade não encontrada")

        return self._montar_read(
            atividade,
            ong.nome,
            ong_endereco=ong.endereco,
            ong_contato=ong.contato,
        )

    def minhas_do_voluntario(self, usuario: dict) -> List[MinhaAtividadeRead]:
        if usuario["tipo"] != "voluntario":
            raise AcessoNegado("Apenas voluntários podem acessar suas atividades.")

        resultado = []
        for inscricao in self.inscricoes.listar_por_voluntario(usuario["id"]):
            atividade = self.atividades.obter_por_id(inscricao.atividade_id)
            if not atividade:
                continue

            ong = self.ongs.obter_por_id(atividade.ong_id)
            if not ong:
                continue

            resultado.append(
                MinhaAtividadeRead(
                    id=inscricao.id,
                    atividade_id=atividade.id,
                    titulo=atividade.titulo,
                    descricao=atividade.descricao,
                    dias=atividade.dias,
                    horario=atividade.horario,
                    detalhes=atividade.detalhes,
                    vagas=atividade.vagas,
                    ong_id=atividade.ong_id,
                    ong_nome=ong.nome,
                    status=inscricao.status,
                    data_inscricao=inscricao.data_inscricao,
                )
            )

        return resultado

    # ================= INSCRIÇÕES =================

    def inscrever(
        self,
        atividade_id: int,
        dados: InscricaoAtividadeCreate,
        usuario: dict,
    ) -> InscricaoAtividadeRead:
        logger.info(
            f"Usuário {usuario['id']} tentando se inscrever na atividade {atividade_id}"
        )

        if usuario["tipo"] != "voluntario":
            raise AcessoNegado(
                "Apenas usuários cadastrados como voluntários podem se inscrever."
            )

        atividade = self.atividades.obter_por_id(atividade_id)
        if not atividade:
            raise NaoEncontrado("Atividade não encontrada")

        if self.inscricoes.obter_do_voluntario(atividade_id, usuario["id"]):
            raise RequisicaoInvalida("Você já está inscrito nesta atividade.")

        # Regra: inscrições recusadas não ocupam vaga.
        if len(self.inscricoes.listar_nao_recusadas(atividade_id)) >= atividade.vagas:
            raise RequisicaoInvalida("Não há mais vagas disponíveis.")

        inscricao = self.inscricoes.salvar(
            InscricaoAtividade(
                atividade_id=atividade_id,
                voluntario_id=usuario["id"],
                telefone=dados.telefone,
                motivo=dados.motivo,
                status="Pendente",
            )
        )

        voluntario = self.usuarios.obter_por_id(usuario["id"])

        logger.info(f"Inscrição criada: {inscricao.id}")

        return InscricaoAtividadeRead(
            id=inscricao.id,
            atividade_id=atividade_id,
            voluntario_id=usuario["id"],
            voluntario_nome=usuario["nome"],
            voluntario_email=voluntario.email,
            telefone=inscricao.telefone,
            motivo=inscricao.motivo,
            data_inscricao=inscricao.data_inscricao,
            status=inscricao.status,
        )

    def listar_inscricoes(
        self, atividade_id: int, ong: dict
    ) -> List[InscricaoAtividadeRead]:
        atividade = self.atividades.obter_por_id(atividade_id)
        if not atividade:
            raise NaoEncontrado("Atividade não encontrada")

        if atividade.ong_id != ong["id"]:
            raise AcessoNegado("Você não pode visualizar as inscrições desta atividade.")

        resultado = []
        for inscricao in self.inscricoes.listar_por_atividade(atividade_id):
            voluntario = self.usuarios.obter_por_id(inscricao.voluntario_id)
            if not voluntario:
                continue

            resultado.append(
                InscricaoAtividadeRead(
                    id=inscricao.id,
                    atividade_id=inscricao.atividade_id,
                    voluntario_id=inscricao.voluntario_id,
                    voluntario_nome=voluntario.nome,
                    voluntario_email=voluntario.email,
                    telefone=inscricao.telefone,
                    motivo=inscricao.motivo,
                    data_inscricao=inscricao.data_inscricao,
                    status=inscricao.status,
                )
            )

        return resultado

    def alterar_status_inscricao(
        self, inscricao_id: int, status_novo: str, ong: dict
    ) -> InscricaoAtividade:
        if status_novo not in STATUS_INSCRICAO_VALIDOS:
            raise RequisicaoInvalida("Status inválido.")

        inscricao = self.inscricoes.obter_por_id(inscricao_id)
        if not inscricao:
            raise NaoEncontrado("Inscrição não encontrada.")

        atividade = self.atividades.obter_por_id(inscricao.atividade_id)
        if not atividade:
            raise NaoEncontrado("Atividade não encontrada.")

        if atividade.ong_id != ong["id"]:
            raise AcessoNegado("Você não pode alterar esta inscrição.")

        inscricao.status = status_novo
        return self.inscricoes.salvar(inscricao)