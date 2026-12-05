from fastapi import APIRouter, Depends, File, HTTPException, Request, UploadFile, status

from ..dependencias import obter_usuario_servico, ong_logada, usuario_logado
from ..schemas import UserCreate, UserRead
from ..servicos.usuario_servico import UsuarioServico

router = APIRouter(prefix="/api", tags=["Usuários"])


@router.post("/users", response_model=UserRead, status_code=status.HTTP_201_CREATED)
def cadastrar_usuario(
    dados: UserCreate,
    servico: UsuarioServico = Depends(obter_usuario_servico),
):
    return servico.cadastrar(dados)


@router.post("/perfil/foto")
async def enviar_foto_perfil(
    request: Request,
    arquivo: UploadFile = File(...),
    servico: UsuarioServico = Depends(obter_usuario_servico),
):
    usuario = usuario_logado(request)
    ong = ong_logada(request)

    if not usuario and not ong:
        raise HTTPException(status_code=401, detail="Usuário não autenticado")

    conteudo = await arquivo.read()
    caminho = servico.atualizar_foto_perfil(
        usuario, ong, arquivo.filename, arquivo.content_type, conteudo
    )

    return {
        "mensagem": "Foto atualizada com sucesso.",
        "foto": caminho,
    }
