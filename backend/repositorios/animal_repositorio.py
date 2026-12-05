from typing import List, Optional

from sqlmodel import select

from ..models import Animal
from .base import RepositorioBase


class AnimalRepositorio(RepositorioBase):
    def obter_por_id(self, animal_id: int) -> Optional[Animal]:
        return self.db.get(Animal, animal_id)

    def listar(
        self,
        ong_id: Optional[int] = None,
        status: Optional[str] = None,
    ) -> List[Animal]:
        consulta = select(Animal)

        if ong_id is not None:
            consulta = consulta.where(Animal.ong_id == ong_id)

        if status:
            consulta = consulta.where(Animal.status == status)

        return list(self.db.exec(consulta).all())

    def excluir(self, animal: Animal) -> None:
        self.db.delete(animal)
        self.db.commit()