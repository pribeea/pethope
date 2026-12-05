from typing import List, Optional

from sqlmodel import select

from ..models import InscricaoAtividade
from .base import RepositorioBase


class InscricaoRepositorio(RepositorioBase):
    def obter_por_id(self, inscricao_id: int) -> Optional[InscricaoAtividade]:
        return self.db.get(InscricaoAtividade, inscricao_id)

    def obter_do_voluntario(
        self, atividade_id: int, voluntario_id: int
    ) -> Optional[InscricaoAtividade]:
        return self.db.exec(
            select(InscricaoAtividade).where(
                InscricaoAtividade.atividade_id == atividade_id,
                InscricaoAtividade.voluntario_id == voluntario_id,
            )
        ).first()

    def listar_nao_recusadas(self, atividade_id: int) -> List[InscricaoAtividade]:
        return list(
            self.db.exec(
                select(InscricaoAtividade).where(
                    InscricaoAtividade.atividade_id == atividade_id,
                    InscricaoAtividade.status != "Recusada",
                )
            ).all()
        )

    def listar_por_atividade(self, atividade_id: int) -> List[InscricaoAtividade]:
        return list(
            self.db.exec(
                select(InscricaoAtividade).where(
                    InscricaoAtividade.atividade_id == atividade_id
                )
            ).all()
        )

    def listar_por_voluntario(self, voluntario_id: int) -> List[InscricaoAtividade]:
        return list(
            self.db.exec(
                select(InscricaoAtividade).where(
                    InscricaoAtividade.voluntario_id == voluntario_id
                )
            ).all()
        )