import logging
from typing import List, Optional

from ..excecoes import AcessoNegado, NaoEncontrado
from ..models import Animal
from ..repositorios.adocao_repositorio import AdocaoRepositorio
from ..repositorios.animal_repositorio import AnimalRepositorio
from ..repositorios.ong_repositorio import OngRepositorio
from ..schemas import AnimalCreate, AnimalRead, AnimalUpdate
from .armazenamento import ArmazenamentoImagens

logger = logging.getLogger(__name__)


class AnimalServico:
    def __init__(
        self,
        animais: AnimalRepositorio,
        ongs: OngRepositorio,
        adocoes: AdocaoRepositorio,
        imagens_animais: ArmazenamentoImagens,
    ):
        self.animais = animais
        self.ongs = ongs
        self.adocoes = adocoes
        self.imagens_animais = imagens_animais

    def _obter_animal_da_ong(self, animal_id: int, ong: dict) -> Animal:
        """Busca o animal e garante que ele pertence à ONG logada."""
        animal = self.animais.obter_por_id(animal_id)
        if not animal:
            logger.warning(f"Animal não encontrado: {animal_id}")
            raise NaoEncontrado("Animal não encontrado")
        if animal.ong_id != ong["id"]:
            logger.warning(f"ONG {ong['id']} tentou alterar animal de outra ONG: {animal_id}")
            raise AcessoNegado("Animal não pertence à sua ONG")
        return animal

    def cadastrar(self, dados: AnimalCreate, ong: dict) -> Animal:
        logger.info(f"Tentativa de cadastro de animal pela ONG: {ong['id']}")

        animal = Animal(
            nome=dados.nome,
            especie=dados.especie,
            raca=dados.raca,
            idade=dados.idade,
            unidade_idade=dados.unidade_idade,
            sexo=dados.sexo,
            descricao=dados.descricao,
            status="Disponível",
            ong_id=ong["id"],
        )
        animal = self.animais.salvar(animal)

        logger.info(f"Animal cadastrado com sucesso: {animal.id} - {animal.nome}")
        return animal

    def listar(
        self,
        status_filtro: Optional[str],
        ong_id: Optional[int],
        ong: Optional[dict],
        usuario: Optional[dict],
    ) -> List[AnimalRead]:
        """Lista animais.

        ong: ONG logada, quando a listagem é "só os meus animais".
        usuario: usuário logado (usado para esconder animais que ele já
        solicitou e estão com solicitação pendente).
        """
        if ong:
            logger.info(f"Listando animais da ONG: {ong['id']}")
            filtro_ong = ong["id"]
        else:
            if ong_id is not None:
                logger.info(f"Listando animais da ONG {ong_id}")
            filtro_ong = ong_id

        animais = self.animais.listar(ong_id=filtro_ong, status=status_filtro)

        if not ong and usuario:
            ids_pendentes = self.adocoes.ids_animais_pendentes_do_usuario(usuario["id"])
            if ids_pendentes:
                animais = [a for a in animais if a.id not in ids_pendentes]

        resultado = []
        for animal in animais:
            dono = self.ongs.obter_por_id(animal.ong_id)
            if not dono:
                continue

            resultado.append(
                AnimalRead(
                    id=animal.id,
                    nome=animal.nome,
                    especie=animal.especie,
                    raca=animal.raca,
                    idade=animal.idade,
                    unidade_idade=animal.unidade_idade,
                    sexo=animal.sexo,
                    descricao=animal.descricao,
                    status=animal.status,
                    ong_id=animal.ong_id,
                    ong_nome=dono.nome,
                    foto=animal.foto,
                )
            )

        return resultado

    def detalhes(self, animal_id: int) -> Animal:
        animal = self.animais.obter_por_id(animal_id)
        if not animal:
            logger.warning(f"Animal não encontrado: {animal_id}")
            raise NaoEncontrado("Animal não encontrado")
        return animal

    def editar(self, animal_id: int, dados: AnimalUpdate, ong: dict) -> Animal:
        logger.info(f"Tentativa de editar animal {animal_id} pela ONG: {ong['id']}")

        animal = self._obter_animal_da_ong(animal_id, ong)

        for campo, valor in dados.model_dump(exclude_unset=True).items():
            setattr(animal, campo, valor)

        animal = self.animais.salvar(animal)

        logger.info(f"Animal editado com sucesso: {animal_id}")
        return animal

    def atualizar_foto(
        self,
        animal_id: int,
        ong: dict,
        nome_original: Optional[str],
        content_type: Optional[str],
        conteudo: bytes,
    ) -> Animal:
        logger.info(
            f"Tentativa de atualizar foto do animal {animal_id} pela ONG: {ong['id']}"
        )

        animal = self._obter_animal_da_ong(animal_id, ong)

        caminho_novo = self.imagens_animais.salvar(nome_original, content_type, conteudo)

        foto_antiga = animal.foto
        animal.foto = caminho_novo
        animal = self.animais.salvar(animal)

        self.imagens_animais.remover(foto_antiga)

        logger.info(f"Foto do animal {animal_id} atualizada com sucesso")
        return animal

    def excluir(self, animal_id: int, ong: dict) -> None:
        logger.info(f"Tentativa de excluir animal {animal_id} pela ONG: {ong['id']}")

        animal = self._obter_animal_da_ong(animal_id, ong)
        self.animais.excluir(animal)

        logger.info(f"Animal excluído com sucesso: {animal_id}")
