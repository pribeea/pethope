import logging
from typing import Optional

from werkzeug.security import check_password_hash

from ..auth import criar_token
from ..excecoes import NaoAutenticado
from ..repositorios.ong_repositorio import OngRepositorio
from ..repositorios.usuario_repositorio import UsuarioRepositorio
from ..schemas import MeResponse

logger = logging.getLogger(__name__)


def limpar_cnpj(cnpj: str) -> str:
    return cnpj.replace(".", "").replace("/", "").replace("-", "").strip()


class AutenticacaoServico:
    def __init__(self, usuarios: UsuarioRepositorio, ongs: OngRepositorio):
        self.usuarios = usuarios
        self.ongs = ongs

    def login_usuario(self, email: str, senha: str) -> dict:
        logger.info(f"Tentativa de login: {email}")

        user = self.usuarios.obter_por_email(email)

        if user and check_password_hash(user.senha, senha):
            token = criar_token(
                user.id,
                user.nome,
                tipo_sessao="usuario",
                tipo_usuario=user.tipo,
            )
            logger.info(f"Login bem-sucedido: {user.id} - {user.email}")
            return {
                "ok": True,
                "nome": user.nome,
                "tipo": user.tipo,
                "access_token": token,
                "token_type": "bearer",
            }

        logger.warning(f"Tentativa de login falhou: {email}")
        raise NaoAutenticado("Login inválido")

    def login_ong(self, cnpj: str, senha: str) -> dict:
        cnpj = limpar_cnpj(cnpj)
        logger.info(f"Tentativa de login ONG: {cnpj}")

        ong = self.ongs.obter_por_cnpj(cnpj)

        if ong and check_password_hash(ong.senha, senha):
            token = criar_token(ong.id, ong.nome, tipo_sessao="ong")
            logger.info(f"Login ONG bem-sucedido: {ong.id} - {ong.nome}")
            return {
                "ok": True,
                "nome": ong.nome,
                "access_token": token,
                "token_type": "bearer",
            }

        logger.warning(f"Tentativa de login ONG falhou: {cnpj}")
        raise NaoAutenticado("CNPJ ou senha inválidos")

    def identificar_sessao(
        self, usuario: Optional[dict], ong: Optional[dict]
    ) -> MeResponse:
        """Monta os dados de quem está logado (usuário, ONG ou ninguém)."""
        if usuario:
            user = self.usuarios.obter_por_id(usuario["id"])

            return MeResponse(
                autenticado=True,
                tipo_sessao="usuario",
                id=usuario["id"],
                nome=usuario["nome"],
                tipo_usuario=usuario["tipo"],
                foto=user.foto if user else None,
            )

        if ong:
            ong_db = self.ongs.obter_por_id(ong["id"])
        
            return MeResponse(
                autenticado=True,
                tipo_sessao="ong",
                id=ong["id"],
                nome=ong_db.nome if ong_db else ong["nome"],
                endereco=ong_db.endereco if ong_db else None,
                contato=ong_db.contato if ong_db else None,
                foto=ong_db.foto if ong_db else None,
            )
        return MeResponse(autenticado=False)
