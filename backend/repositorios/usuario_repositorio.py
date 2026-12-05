from typing import Optional

from sqlmodel import select

from ..models import User
from .base import RepositorioBase


class UsuarioRepositorio(RepositorioBase):
    def obter_por_id(self, usuario_id: int) -> Optional[User]:
        return self.db.get(User, usuario_id)

    def obter_por_email(self, email: str) -> Optional[User]:
        return self.db.exec(select(User).where(User.email == email)).first()