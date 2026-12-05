import logging
from typing import List, Optional

from ..excecoes import NaoEncontrado
from ..models import Doacao
from ..repositorios.doacao_repositorio import DoacaoRepositorio
from ..repositorios.ong_repositorio import OngRepositorio
from ..schemas import DoacaoConfirmarResponse, DoacaoCreate, DoacaoRead
from .pagamento import gerar_dados_pagamento_fake, gerar_qr_code_base64

logger = logging.getLogger(__name__)


class DoacaoServico:
    def __init__(self, doacoes: DoacaoRepositorio, ongs: OngRepositorio):
        self.doacoes = doacoes
        self.ongs = ongs

    @staticmethod
    def _montar_read(doacao: Doacao, ong_nome: str) -> DoacaoRead:
        return DoacaoRead(
            id=doacao.id,
            ong_id=doacao.ong_id,
            ong_nome=ong_nome,
            valor=doacao.valor,
            metodo=doacao.metodo,
            status=doacao.status,
            codigo_pagamento=doacao.codigo_pagamento,
            link_pagamento=doacao.link_pagamento,
            qr_code_base64=gerar_qr_code_base64(doacao.codigo_pagamento),
            nome_doador=doacao.nome_doador,
            data_criacao=doacao.data_criacao,
        )

    def _nome_da_ong(self, ong_id: int) -> str:
        ong = self.ongs.obter_por_id(ong_id)
        return ong.nome if ong else "ONG"

    def criar(self, dados: DoacaoCreate, usuario: Optional[dict]) -> DoacaoRead:
        """Inicia uma doação: qualquer pessoa pode doar, logada ou não."""
        logger.info(f"Nova doação sendo iniciada para a ONG {dados.ong_id}")

        ong = self.ongs.obter_por_id(dados.ong_id)
        if not ong:
            logger.warning(f"Tentativa de doação para ONG inexistente: {dados.ong_id}")
            raise NaoEncontrado("ONG não encontrada")

        nome_doador = (
            dados.nome_doador
            or (usuario["nome"] if usuario else None)
            or "Doador anônimo"
        )

        doacao = self.doacoes.salvar(
            Doacao(
                ong_id=dados.ong_id,
                usuario_id=usuario["id"] if usuario else None,
                nome_doador=nome_doador,
                valor=dados.valor,
                metodo="Pix",
                status="Pendente",
            )
        )

        codigo, link = gerar_dados_pagamento_fake(doacao.id)
        doacao.codigo_pagamento = codigo
        doacao.link_pagamento = link
        doacao = self.doacoes.salvar(doacao)

        logger.info(f"Doação criada: {doacao.id} - R${doacao.valor:.2f} para a ONG {ong.id}")
        return self._montar_read(doacao, ong.nome)

    def minhas(self, usuario: dict) -> List[DoacaoRead]:
        logger.info(f"Listando doações do usuário: {usuario['id']}")

        return [
            self._montar_read(doacao, self._nome_da_ong(doacao.ong_id))
            for doacao in self.doacoes.listar_por_usuario(usuario["id"])
        ]

    def recebidas(self, ong: dict) -> List[DoacaoRead]:
        logger.info(f"Listando doações recebidas pela ONG: {ong['id']}")

        return [
            self._montar_read(doacao, ong["nome"])
            for doacao in self.doacoes.listar_por_ong(ong["id"])
        ]

    def detalhes(self, doacao_id: int) -> DoacaoRead:
        """Público: permite reabrir a página de pagamento a partir do link gerado."""
        doacao = self.doacoes.obter_por_id(doacao_id)
        if not doacao:
            raise NaoEncontrado("Doação não encontrada")

        return self._montar_read(doacao, self._nome_da_ong(doacao.ong_id))

    def confirmar(self, doacao_id: int) -> DoacaoConfirmarResponse:
        """Simula a confirmação do pagamento (não há gateway real integrado)."""
        doacao = self.doacoes.obter_por_id(doacao_id)
        if not doacao:
            raise NaoEncontrado("Doação não encontrada")

        if doacao.status == "Paga":
            return DoacaoConfirmarResponse(
                mensagem="Esta doação já havia sido confirmada.",
                status=doacao.status,
            )

        doacao.status = "Paga"
        self.doacoes.adicionar(doacao)
        self.doacoes.confirmar()

        logger.info(f"Doação confirmada (simulação): {doacao_id}")
        return DoacaoConfirmarResponse(
            mensagem="Pagamento confirmado com sucesso! Muito obrigado pela doação.",
            status=doacao.status,
        )