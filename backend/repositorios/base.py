from sqlmodel import Session


class RepositorioBase:
    """Camada de acesso a dados."""

    def __init__(self, db: Session):
        self.db = db

    def adicionar(self, objeto) -> None:
        """Marca o objeto para gravação (sem commit)."""
        self.db.add(objeto)

    def confirmar(self) -> None:
        """Confirma (commit) a transação atual."""
        self.db.commit()

    def salvar(self, objeto):
        """Grava o objeto, confirma e recarrega seus dados."""
        self.db.add(objeto)
        self.db.commit()
        self.db.refresh(objeto)
        return objeto