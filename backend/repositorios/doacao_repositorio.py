from typing import List, Optional

from sqlmodel import select

from ..models import Doacao
from .base import RepositorioBase


class DoacaoRepositorio(RepositorioBase):
    def obter_por_id(self, doacao_id: int) -> Optional[Doacao]:
        return self.db.get(Doacao, doacao_id)

    def listar_por_usuario(self, usuario_id: int) -> List[Doacao]:
        return list(
            self.db.exec(
                select(Doacao)
                .where(Doacao.usuario_id == usuario_id)
                .order_by(Doacao.data_criacao.desc())
            ).all()
        )

    def listar_por_ong(self, ong_id: int) -> List[Doacao]:
        return list(
            self.db.exec(
                select(Doacao)
                .where(Doacao.ong_id == ong_id)
                .order_by(Doacao.data_criacao.desc())
            ).all()
        )