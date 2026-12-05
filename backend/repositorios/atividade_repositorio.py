from typing import List, Optional

from sqlmodel import delete, select

from ..models import Atividade, InscricaoAtividade
from .base import RepositorioBase


class AtividadeRepositorio(RepositorioBase):
    def obter_por_id(self, atividade_id: int) -> Optional[Atividade]:
        return self.db.get(Atividade, atividade_id)

    def listar(self) -> List[Atividade]:
        return list(self.db.exec(select(Atividade)).all())

    def listar_por_ong(self, ong_id: int) -> List[Atividade]:
        return list(
            self.db.exec(
                select(Atividade).where(Atividade.ong_id == ong_id)
            ).all()
        )

    def excluir_com_inscricoes(self, atividade: Atividade) -> None:
        self.db.exec(
            delete(InscricaoAtividade).where(
                InscricaoAtividade.atividade_id == atividade.id
            )
        )
        self.db.delete(atividade)
        self.db.commit()