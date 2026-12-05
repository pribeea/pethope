from typing import List, Optional, Set

from sqlmodel import select

from ..models import Adocao, FormularioAdocao
from .base import RepositorioBase


class AdocaoRepositorio(RepositorioBase):
    def obter_por_id(self, adocao_id: int) -> Optional[Adocao]:
        return self.db.get(Adocao, adocao_id)

    def obter_pendente(self, animal_id: int, usuario_id: int) -> Optional[Adocao]:
        return self.db.exec(
            select(Adocao).where(
                Adocao.animal_id == animal_id,
                Adocao.usuario_id == usuario_id,
                Adocao.status == "Pendente",
            )
        ).first()

    def ids_animais_pendentes_do_usuario(self, usuario_id: int) -> Set[int]:
        return set(
            self.db.exec(
                select(Adocao.animal_id).where(
                    Adocao.usuario_id == usuario_id,
                    Adocao.status == "Pendente",
                )
            ).all()
        )

    def listar_por_usuario(self, usuario_id: int) -> List[Adocao]:
        return list(
            self.db.exec(
                select(Adocao).where(Adocao.usuario_id == usuario_id)
            ).all()
        )

    def listar_todas(self) -> List[Adocao]:
        return list(self.db.exec(select(Adocao)).all())

    def listar_pendentes_do_animal(
        self, animal_id: int, exceto_adocao_id: int
    ) -> List[Adocao]:
        return list(
            self.db.exec(
                select(Adocao).where(
                    Adocao.animal_id == animal_id,
                    Adocao.id != exceto_adocao_id,
                    Adocao.status == "Pendente",
                )
            ).all()
        )

    def obter_formulario(self, adocao_id: int) -> Optional[FormularioAdocao]:
        return self.db.exec(
            select(FormularioAdocao).where(FormularioAdocao.adocao_id == adocao_id)
        ).first()