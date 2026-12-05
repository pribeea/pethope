import logging
from pathlib import Path
from typing import Optional
from uuid import uuid4

from ..excecoes import RequisicaoInvalida

logger = logging.getLogger(__name__)

EXTENSOES_PERMITIDAS = {".jpg", ".jpeg", ".png", ".webp"}


class ArmazenamentoImagens:
    """Valida e grava imagens enviadas pelos usuários em uma pasta do disco."""

    def __init__(self, pasta: Path, url_base: str, limite_bytes: Optional[int] = None):
        self.pasta = pasta
        self.url_base = url_base.rstrip("/")
        self.limite_bytes = limite_bytes

    def salvar(
        self,
        nome_original: Optional[str],
        content_type: Optional[str],
        conteudo: bytes,
    ) -> str:
        """Valida a imagem, grava no disco e devolve o caminho público (URL)."""
        if not content_type or not content_type.startswith("image/"):
            raise RequisicaoInvalida("O arquivo enviado deve ser uma imagem")

        extensao = Path(nome_original or "").suffix.lower()
        if extensao not in EXTENSOES_PERMITIDAS:
            raise RequisicaoInvalida(
                "Formato de imagem não permitido. Use JPG, JPEG, PNG ou WEBP."
            )

        if self.limite_bytes is not None and len(conteudo) > self.limite_bytes:
            limite_mb = self.limite_bytes // (1024 * 1024)
            raise RequisicaoInvalida(f"A imagem deve ter no máximo {limite_mb} MB.")

        nome_arquivo = f"{uuid4().hex}{extensao}"
        with open(self.pasta / nome_arquivo, "wb") as arquivo:
            arquivo.write(conteudo)

        return f"{self.url_base}/{nome_arquivo}"

    def remover(self, caminho_publico: Optional[str]) -> None:
        """Apaga uma imagem antiga (ignora se não existir)."""
        if not caminho_publico:
            return

        caminho = Path(caminho_publico.lstrip("/"))
        if caminho.exists():
            try:
                caminho.unlink()
            except Exception as erro:
                logger.warning(f"Não foi possível excluir a foto antiga: {erro}")