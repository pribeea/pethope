import logging
from datetime import date
from typing import List

from ..excecoes import AcessoNegado, NaoEncontrado, RequisicaoInvalida
from ..models import Adocao, FormularioAdocao
from ..repositorios.adocao_repositorio import AdocaoRepositorio
from ..repositorios.animal_repositorio import AnimalRepositorio
from ..repositorios.usuario_repositorio import UsuarioRepositorio
from ..schemas import AdocaoRead, AdocaoSolicitar, SolicitacaoRead

logger = logging.getLogger(__name__)


class AdocaoServico:
    def __init__(
        self,
        adocoes: AdocaoRepositorio,
        animais: AnimalRepositorio,
        usuarios: UsuarioRepositorio,
    ):
        self.adocoes = adocoes
        self.animais = animais
        self.usuarios = usuarios

    def solicitar(self, animal_id: int, dados: AdocaoSolicitar, usuario: dict) -> None:
        logger.info(
            f"Tentativa de solicitar adoção do animal {animal_id} pelo usuário: {usuario['id']}"
        )

        animal = self.animais.obter_por_id(animal_id)
        if not animal:
            logger.warning(f"Animal não encontrado para adoção: {animal_id}")
            raise NaoEncontrado("Animal não encontrado")

        if animal.status != "Disponível":
            logger.warning(f"Tentativa de adotar animal não disponível: {animal_id}")
            raise RequisicaoInvalida("Animal não está disponível para adoção")

        if self.adocoes.obter_pendente(animal_id, usuario["id"]):
            logger.warning(
                f"Usuário {usuario['id']} já tem solicitação pendente para o animal {animal_id}"
            )
            raise RequisicaoInvalida("Você já tem uma solicitação pendente para este animal")

        nova_adocao = self.adocoes.salvar(
            Adocao(
                usuario_id=usuario["id"],
                animal_id=animal_id,
                data=date.today(),
                status="Pendente",
            )
        )

        self.adocoes.salvar(
            FormularioAdocao(
                adocao_id=nova_adocao.id,
                telefone=dados.telefone,
                endereco=dados.endereco,
                cpf=dados.cpf,
                rg=dados.rg,
                motivo=dados.motivo,
            )
        )

        logger.info(f"Solicitação de adoção criada: {nova_adocao.id}")

    def minhas(self, usuario: dict) -> List[AdocaoRead]:
        logger.info(f"Listando adoções do usuário: {usuario['id']}")

        resultado = []
        for adocao in self.adocoes.listar_por_usuario(usuario["id"]):
            animal = self.animais.obter_por_id(adocao.animal_id)
            if animal:
                resultado.append(
                    AdocaoRead(
                        id=adocao.id,
                        animal=animal,
                        status=adocao.status,
                        data=adocao.data,
                    )
                )

        return resultado

    def solicitacoes_da_ong(self, ong: dict) -> List[SolicitacaoRead]:
        logger.info(f"Listando solicitações da ONG: {ong['id']}")

        resultado = []
        for adocao in self.adocoes.listar_todas():
            animal = self.animais.obter_por_id(adocao.animal_id)
            if not animal or animal.ong_id != ong["id"]:
                continue

            usuario = self.usuarios.obter_por_id(adocao.usuario_id)
            if usuario:
                resultado.append(
                    SolicitacaoRead(
                        id=adocao.id,
                        animal=animal,
                        usuario=usuario,
                        status=adocao.status,
                        formulario=self.adocoes.obter_formulario(adocao.id),
                    )
                )

        return resultado

    def _obter_pendente_da_ong(self, adocao_id: int, ong: dict, acao: str):
        """Busca a solicitação e valida dono (ONG) e situação (pendente)."""
        adocao = self.adocoes.obter_por_id(adocao_id)
        if not adocao:
            logger.warning(f"Solicitação não encontrada: {adocao_id}")
            raise NaoEncontrado("Solicitação não encontrada")

        animal = self.animais.obter_por_id(adocao.animal_id)
        if animal.ong_id != ong["id"]:
            logger.warning(f"Tentativa de {acao} solicitação de outra ONG: {adocao_id}")
            raise AcessoNegado("Solicitação não pertence à sua ONG")

        if adocao.status != "Pendente":
            logger.warning(f"Tentativa de {acao} solicitação já processada: {adocao_id}")
            raise RequisicaoInvalida("Solicitação já foi processada")

        return adocao, animal

    def aprovar(self, adocao_id: int, ong: dict) -> None:
        logger.info(f"Tentativa de aprovar adoção {adocao_id} pela ONG: {ong['id']}")

        adocao, animal = self._obter_pendente_da_ong(adocao_id, ong, "aprovar")

        adocao.status = "Aprovada"
        animal.status = "Adotado"
        self.adocoes.adicionar(adocao)
        self.animais.adicionar(animal)

        # Regra: ao aprovar uma solicitação, as outras pendentes do mesmo animal são recusadas.
        outras_pendentes = self.adocoes.listar_pendentes_do_animal(animal.id, adocao.id)
        for outra in outras_pendentes:
            outra.status = "Recusada"
            self.adocoes.adicionar(outra)
        if outras_pendentes:
            logger.info(
                f"{len(outras_pendentes)} outra(s) solicitação(ões) pendente(s) do animal "
                f"{animal.id} recusada(s) automaticamente após aprovação de {adocao.id}"
            )

        self.adocoes.confirmar()
        logger.info(f"Adoção aprovada: {adocao_id}")

    def recusar(self, adocao_id: int, ong: dict) -> None:
        logger.info(f"Tentativa de recusar adoção {adocao_id} pela ONG: {ong['id']}")

        adocao, animal = self._obter_pendente_da_ong(adocao_id, ong, "recusar")

        adocao.status = "Recusada"
        animal.status = "Disponível"
        self.adocoes.adicionar(adocao)
        self.animais.adicionar(animal)
        self.adocoes.confirmar()

        logger.info(f"Adoção recusada: {adocao_id}")