import logging
from typing import List

from werkzeug.security import generate_password_hash

from ..excecoes import Conflito, NaoEncontrado
from ..models import Ong
from ..repositorios.ong_repositorio import OngRepositorio
from ..schemas import OngCreate

logger = logging.getLogger(__name__)


class OngServico:
    def __init__(self, ongs: OngRepositorio):
        self.ongs = ongs

    def cadastrar(self, dados: OngCreate) -> Ong:
        logger.info(f"Tentativa de cadastro de ONG: {dados.cnpj}")

        if self.ongs.obter_por_cnpj(dados.cnpj):
            logger.warning(f"Tentativa de cadastro com CNPJ já existente: {dados.cnpj}")
            raise Conflito("CNPJ já cadastrado")

        ong = Ong(
            nome=dados.nome,
            cnpj=dados.cnpj,
            endereco=dados.endereco,
            contato=dados.contato,
            senha=generate_password_hash(dados.senha),
        )
        ong = self.ongs.salvar(ong)

        logger.info(f"ONG cadastrada com sucesso: {ong.id} - {ong.cnpj}")
        return ong

    def listar(self) -> List[Ong]:
        logger.info("Listando ONGs cadastradas")
        return self.ongs.listar()

    def detalhes(self, ong_id: int) -> Ong:
        ong = self.ongs.obter_por_id(ong_id)
        if not ong:
            logger.warning(f"ONG não encontrada: {ong_id}")
            raise NaoEncontrado("ONG não encontrada")
        return ong