from typing import List, Optional

from sqlmodel import select

from ..models import Ong
from .base import RepositorioBase


class OngRepositorio(RepositorioBase):
    def obter_por_id(self, ong_id: int) -> Optional[Ong]:
        return self.db.get(Ong, ong_id)

    def obter_por_cnpj(self, cnpj: str) -> Optional[Ong]:
        return self.db.exec(select(Ong).where(Ong.cnpj == cnpj)).first()

    def listar(self) -> List[Ong]:
        return list(self.db.exec(select(Ong)).all())