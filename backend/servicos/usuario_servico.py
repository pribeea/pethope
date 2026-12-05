import logging
from typing import Optional

from werkzeug.security import generate_password_hash

from ..excecoes import Conflito, NaoEncontrado
from ..models import User
from ..repositorios.ong_repositorio import OngRepositorio
from ..repositorios.usuario_repositorio import UsuarioRepositorio
from ..schemas import UserCreate
from .armazenamento import ArmazenamentoImagens

logger = logging.getLogger(__name__)


class UsuarioServico:
    def __init__(
        self,
        usuarios: UsuarioRepositorio,
        ongs: OngRepositorio,
        imagens_perfil: ArmazenamentoImagens,
    ):
        self.usuarios = usuarios
        self.ongs = ongs
        self.imagens_perfil = imagens_perfil

    def cadastrar(self, dados: UserCreate) -> User:
        logger.info(f"Tentativa de cadastro de usuário: {dados.email}")

        if self.usuarios.obter_por_email(dados.email):
            logger.warning(f"Tentativa de cadastro com email já existente: {dados.email}")
            raise Conflito("Email já existe")

        user = User(
            nome=dados.nome,
            email=dados.email,
            senha=generate_password_hash(dados.senha),
            tipo=dados.tipo,
        )
        user = self.usuarios.salvar(user)

        logger.info(f"Usuário cadastrado com sucesso: {user.id} - {user.email}")
        return user

    def atualizar_foto_perfil(
        self,
        usuario: Optional[dict],
        ong: Optional[dict],
        nome_original: Optional[str],
        content_type: Optional[str],
        conteudo: bytes,
    ) -> str:
        """Atualiza a foto do usuário logado (ou da ONG logada).

        Devolve o caminho público da nova foto.
        """
        caminho_publico = self.imagens_perfil.salvar(
            nome_original, content_type, conteudo
        )

        if usuario:
            user = self.usuarios.obter_por_id(usuario["id"])
            if not user:
                raise NaoEncontrado("Usuário não encontrado.")
            user.foto = caminho_publico
            self.usuarios.salvar(user)
        else:
            ong_db = self.ongs.obter_por_id(ong["id"])
            if not ong_db:
                raise NaoEncontrado("ONG não encontrada.")
            ong_db.foto = caminho_publico
            self.ongs.salvar(ong_db)

        return caminho_publico