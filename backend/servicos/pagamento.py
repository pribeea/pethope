import base64
import io
from uuid import uuid4

import qrcode

def gerar_dados_pagamento_fake(doacao_id: int) -> tuple[str, str]:
    """Gera um código de pagamento e um link de pagamento fictícios,
    únicos por doação, apenas para fins de demonstração."""
    codigo = f"PETHOPE-DOACAO-{doacao_id:06d}-{uuid4().hex[:12].upper()}"
    link = f"https://pagamento-simulado.pethope.local/doacao/{doacao_id}"
    return codigo, link


def gerar_qr_code_base64(dado: str) -> str:
    """Gera a imagem (PNG em base64) de um QR code a partir de um texto."""
    qr = qrcode.QRCode(version=1, box_size=8, border=2)
    qr.add_data(dado)
    qr.make(fit=True)
    imagem = qr.make_image(fill_color="#3C0D3C", back_color="white")

    buffer = io.BytesIO()
    imagem.save(buffer, format="PNG")
    codificado = base64.b64encode(buffer.getvalue()).decode("utf-8")
    return f"data:image/png;base64,{codificado}"