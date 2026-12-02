import base64
import io
import logging
from datetime import date
from typing import List, Optional
from uuid import uuid4
from pathlib import Path

import qrcode
from fastapi import Depends, FastAPI, HTTPException, Request, status, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from sqlmodel import Session, select, delete
from werkzeug.security import check_password_hash, generate_password_hash
from fastapi.staticfiles import StaticFiles 

from .auth import criar_token, payload_da_requisicao
from .database import engine, get_session
from .models import Adocao, Animal, Doacao, FormularioAdocao, Ong, User, Atividade, InscricaoAtividade
from .schemas import (
    AdocaoRead,
    AdocaoSolicitar,
    AnimalCreate,
    AnimalRead,
    AnimalUpdate,
    DoacaoConfirmarResponse,
    DoacaoCreate,
    DoacaoRead,
    LoginOng,
    LoginUsuario,
    MeResponse,
    OngCreate,
    OngRead,
    SolicitacaoRead,
    UserCreate,
    UserRead,
    AtividadeCreate,
    AtividadeUpdate,
    AtividadeRead,
    InscricaoAtividadeCreate,
    InscricaoAtividadeRead,
    MinhaAtividadeRead,
)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def limpar_cnpj(cnpj: str) -> str:
    return cnpj.replace(".", "").replace("/", "").replace("-", "").strip()


app = FastAPI(
    title="PetHope API",
    description="API REST do PetHope, consumida pelo frontend Vue.js",
    version="1.0.0",
)

UPLOAD_DIR = Path("uploads/animais")
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
PERFIL_UPLOAD_DIR = Path("uploads/perfis")
PERFIL_UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def on_startup():
    logger.info("Aplicação iniciada (schema gerenciado via Alembic)")


# ================= HELPERS DE AUTENTICAÇÃO (JWT) =================

def usuario_logado(request: Request) -> Optional[dict]:
    payload = payload_da_requisicao(request)
    if payload and payload.get("tipo_sessao") == "usuario":
        return {
            "id": int(payload["sub"]),
            "nome": payload.get("nome"),
            "tipo": payload.get("tipo_usuario"),
        }
    return None


def ong_logada(request: Request) -> Optional[dict]:
    payload = payload_da_requisicao(request)
    if payload and payload.get("tipo_sessao") == "ong":
        return {
            "id": int(payload["sub"]),
            "nome": payload.get("nome"),
        }
    return None


def exigir_usuario(request: Request) -> dict:
    usuario = usuario_logado(request)
    if not usuario:
        raise HTTPException(status_code=401, detail="Usuário não autenticado")
    return usuario


def exigir_ong(request: Request) -> dict:
    ong = ong_logada(request)
    if not ong:
        raise HTTPException(status_code=401, detail="ONG não autenticada")
    return ong


# ================= USUÁRIOS =================

@app.post("/api/users", response_model=UserRead, status_code=status.HTTP_201_CREATED)
def cadastrar_usuario(dados: UserCreate, db: Session = Depends(get_session)):
    logger.info(f"Tentativa de cadastro de usuário: {dados.email}")
    
    existente = db.exec(select(User).where(User.email == dados.email)).first()
    if existente:
        logger.warning(f"Tentativa de cadastro com email já existente: {dados.email}")
        raise HTTPException(status_code=409, detail="Email já existe")

    user = User(
        nome=dados.nome,
        email=dados.email,
        senha=generate_password_hash(dados.senha),
        tipo=dados.tipo,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    
    logger.info(f"Usuário cadastrado com sucesso: {user.id} - {user.email}")
    return user


@app.post("/api/auth/login")
def login_usuario(dados: LoginUsuario, db: Session = Depends(get_session)):
    logger.info(f"Tentativa de login: {dados.email}")
    
    user = db.exec(select(User).where(User.email == dados.email)).first()

    if user and check_password_hash(user.senha, dados.senha):
        token = criar_token(
            user.id,
            user.nome,
            tipo_sessao="usuario",
            tipo_usuario=user.tipo,
        )
        logger.info(f"Login bem-sucedido: {user.id} - {user.email}")
        return {
            "ok": True,
            "nome": user.nome,
            "tipo": user.tipo,
            "access_token": token,
            "token_type": "bearer",
        }

    logger.warning(f"Tentativa de login falhou: {dados.email}")
    raise HTTPException(status_code=401, detail="Login inválido")


@app.post("/api/auth/logout")
def logout(request: Request):
    # JWT é stateless: o logout efetivo acontece no cliente, que descarta o token.
    usuario = usuario_logado(request)
    ong = ong_logada(request)
    logger.info(
        f"Logout realizado: user_id={usuario['id'] if usuario else None}, "
        f"ong_id={ong['id'] if ong else None}"
    )
    return {"ok": True}


@app.get("/api/auth/me", response_model=MeResponse)
def me(
    request: Request,
    db: Session = Depends(get_session),
):
    usuario = usuario_logado(request)

    if usuario:
        user = db.get(User, usuario["id"])

        return MeResponse(
            autenticado=True,
            tipo_sessao="usuario",
            id=usuario["id"],
            nome=usuario["nome"],
            tipo_usuario=usuario["tipo"],
            foto=user.foto if user else None,
        )

    ong = ong_logada(request)

    if ong:
        ong_db = db.get(Ong, ong["id"])

        return MeResponse(
            autenticado=True,
            tipo_sessao="ong",
            id=ong["id"],
            nome=ong["nome"],
            foto=ong_db.foto if ong_db else None,
        )

    return MeResponse(
        autenticado=False
    )

@app.post("/api/perfil/foto")
async def enviar_foto_perfil(
    request: Request,
    arquivo: UploadFile = File(...),
    db: Session = Depends(get_session),
):
    usuario = usuario_logado(request)
    ong = ong_logada(request)

    if not usuario and not ong:
        raise HTTPException(
            status_code=401,
            detail="Usuário não autenticado"
        )

    if not arquivo.content_type or not arquivo.content_type.startswith("image/"):
        raise HTTPException(
            status_code=400,
            detail="O arquivo precisa ser uma imagem."
        )

    extensao = Path(arquivo.filename or "").suffix.lower()

    extensoes_permitidas = {
        ".jpg",
        ".jpeg",
        ".png",
        ".webp",
    }

    if extensao not in extensoes_permitidas:
        raise HTTPException(
            status_code=400,
            detail="Formato de imagem não permitido."
        )

    nome_arquivo = f"{uuid4().hex}{extensao}"
    caminho = PERFIL_UPLOAD_DIR / nome_arquivo

    conteudo = await arquivo.read()

    if len(conteudo) > 5 * 1024 * 1024:
        raise HTTPException(
            status_code=400,
            detail="A imagem deve ter no máximo 5 MB."
        )

    with open(caminho, "wb") as f:
        f.write(conteudo)

    caminho_banco = f"/uploads/perfis/{nome_arquivo}"

    if usuario:
        user = db.get(User, usuario["id"])

        if not user:
            raise HTTPException(
                status_code=404,
                detail="Usuário não encontrado."
            )

        user.foto = caminho_banco
        db.add(user)

    else:
        ong_db = db.get(Ong, ong["id"])

        if not ong_db:
            raise HTTPException(
                status_code=404,
                detail="ONG não encontrada."
            )

        ong_db.foto = caminho_banco
        db.add(ong_db)

    db.commit()

    return {
        "mensagem": "Foto atualizada com sucesso.",
        "foto": caminho_banco,
    }

# ================= ONGS =================

@app.post("/api/ongs", response_model=OngRead, status_code=status.HTTP_201_CREATED)
def cadastrar_ong(dados: OngCreate, db: Session = Depends(get_session)):
    logger.info(f"Tentativa de cadastro de ONG: {dados.cnpj}")
    
    existente = db.exec(select(Ong).where(Ong.cnpj == dados.cnpj)).first()
    if existente:
        logger.warning(f"Tentativa de cadastro com CNPJ já existente: {dados.cnpj}")
        raise HTTPException(status_code=409, detail="CNPJ já cadastrado")

    ong = Ong(
        nome=dados.nome,
        cnpj=dados.cnpj,
        endereco=dados.endereco,
        contato=dados.contato,
        senha=generate_password_hash(dados.senha),
    )
    db.add(ong)
    db.commit()
    db.refresh(ong)
    
    logger.info(f"ONG cadastrada com sucesso: {ong.id} - {ong.cnpj}")
    return ong


@app.get("/api/ongs", response_model=List[OngRead])
def listar_ongs(db: Session = Depends(get_session)):
    """Lista pública de todas as ONGs cadastradas (usada por adotantes/voluntários)."""
    logger.info("Listando ONGs cadastradas")
    ongs = db.exec(select(Ong)).all()
    return ongs


@app.get("/api/ongs/{ong_id}", response_model=OngRead)
def detalhes_ong(ong_id: int, db: Session = Depends(get_session)):
    """Detalhes públicos de uma ONG específica."""
    ong = db.get(Ong, ong_id)
    if not ong:
        logger.warning(f"ONG não encontrada: {ong_id}")
        raise HTTPException(status_code=404, detail="ONG não encontrada")
    return ong


@app.post("/api/ongs/login")
def login_ong(dados: LoginOng, db: Session = Depends(get_session)):
    cnpj = limpar_cnpj(dados.cnpj)
    logger.info(f"Tentativa de login ONG: {cnpj}")
    
    ong = db.exec(select(Ong).where(Ong.cnpj == cnpj)).first()

    if ong and check_password_hash(ong.senha, dados.senha):
        token = criar_token(ong.id, ong.nome, tipo_sessao="ong")
        logger.info(f"Login ONG bem-sucedido: {ong.id} - {ong.nome}")
        return {
            "ok": True,
            "nome": ong.nome,
            "access_token": token,
            "token_type": "bearer",
        }

    logger.warning(f"Tentativa de login ONG falhou: {cnpj}")
    raise HTTPException(status_code=401, detail="CNPJ ou senha inválidos")


# ================= ANIMAIS =================

@app.post("/api/animals", response_model=AnimalRead, status_code=status.HTTP_201_CREATED)
def cadastrar_animal(
    dados: AnimalCreate,
    request: Request,
    db: Session = Depends(get_session),
    ong: dict = Depends(exigir_ong),
):
    logger.info(f"Tentativa de cadastro de animal pela ONG: {ong['id']}")
    
    animal = Animal(
        nome=dados.nome,
        especie=dados.especie,
        raca=dados.raca,
        idade=dados.idade,
        unidade_idade=dados.unidade_idade,
        sexo=dados.sexo,
        descricao=dados.descricao,
        status="Disponível",
        ong_id=ong["id"],
    )
    db.add(animal)
    db.commit()
    db.refresh(animal)
    
    logger.info(f"Animal cadastrado com sucesso: {animal.id} - {animal.nome}")
    return animal


@app.get("/api/animals", response_model=List[AnimalRead])
def listar_animais(
    request: Request,
    status_filtro: Optional[str] = None,
    ong_id: Optional[int] = None,
    minha_ong: bool = False,
    db: Session = Depends(get_session),
):
    query = select(Animal)

    # ================= FILTRO POR ONG =================

    if minha_ong:
        ong = exigir_ong(request)

        query = query.where(
            Animal.ong_id == ong["id"]
        )

        logger.info(
            f"Listando animais da ONG: {ong['id']}"
        )

    elif ong_id is not None:

        query = query.where(
            Animal.ong_id == ong_id
        )

        logger.info(
            f"Listando animais da ONG {ong_id}"
        )

    # ================= FILTRO POR STATUS =================

    if status_filtro:
        query = query.where(
            Animal.status == status_filtro
        )

    animais = db.exec(query).all()

    # ================= SOLICITAÇÕES PENDENTES =================

    if not minha_ong:

        usuario = usuario_logado(request)

        if usuario:

            ids_pendentes = set(
                db.exec(
                    select(Adocao.animal_id).where(
                        Adocao.usuario_id == usuario["id"],
                        Adocao.status == "Pendente",
                    )
                ).all()
            )

            if ids_pendentes:
                animais = [
                    animal
                    for animal in animais
                    if animal.id not in ids_pendentes
                ]

    # ================= MONTAR RESPOSTA =================

    resultado = []

    for animal in animais:

        ong = db.get(
            Ong,
            animal.ong_id
        )

        if not ong:
            continue

        resultado.append(
            AnimalRead(
                id=animal.id,
                nome=animal.nome,
                especie=animal.especie,
                raca=animal.raca,
                idade=animal.idade,
                sexo=animal.sexo,
                descricao=animal.descricao,
                status=animal.status,
                ong_id=animal.ong_id,
                ong_nome=ong.nome,
                foto=animal.foto,
            )
        )

    return resultado

@app.get("/api/animals/{animal_id}", response_model=AnimalRead)
def detalhes_animal(animal_id: int, db: Session = Depends(get_session)):
    animal = db.get(Animal, animal_id)
    if not animal:
        logger.warning(f"Animal não encontrado: {animal_id}")
        raise HTTPException(status_code=404, detail="Animal não encontrado")
    return animal


@app.put("/api/animals/{animal_id}", response_model=AnimalRead)
def editar_animal(
    animal_id: int,
    dados: AnimalUpdate,
    db: Session = Depends(get_session),
    ong: dict = Depends(exigir_ong),
):
    logger.info(f"Tentativa de editar animal {animal_id} pela ONG: {ong['id']}")
    
    animal = db.get(Animal, animal_id)
    if not animal:
        logger.warning(f"Animal não encontrado para edição: {animal_id}")
        raise HTTPException(status_code=404, detail="Animal não encontrado")
    if animal.ong_id != ong["id"]:
        logger.warning(f"Tentativa de editar animal de outra ONG: {animal_id}")
        raise HTTPException(status_code=403, detail="Animal não pertence à sua ONG")

    for campo, valor in dados.model_dump(exclude_unset=True).items():
        setattr(animal, campo, valor)

    db.add(animal)
    db.commit()
    db.refresh(animal)
    
    logger.info(f"Animal editado com sucesso: {animal_id}")
    return animal

@app.post("/api/animals/{animal_id}/foto", response_model=AnimalRead)
async def atualizar_foto_animal(
    animal_id: int,
    foto: UploadFile = File(...),
    db: Session = Depends(get_session),
    ong: dict = Depends(exigir_ong),
):
    logger.info(
        f"Tentativa de atualizar foto do animal {animal_id} "
        f"pela ONG: {ong['id']}"
    )

    animal = db.get(Animal, animal_id)

    if not animal:
        raise HTTPException(
            status_code=404,
            detail="Animal não encontrado"
        )

    if animal.ong_id != ong["id"]:
        raise HTTPException(
            status_code=403,
            detail="Animal não pertence à sua ONG"
        )

    if not foto.content_type or not foto.content_type.startswith("image/"):
        raise HTTPException(
            status_code=400,
            detail="O arquivo enviado deve ser uma imagem"
        )

    extensoes_permitidas = {".jpg", ".jpeg", ".png", ".webp"}
    extensao = Path(foto.filename or "").suffix.lower()

    if extensao not in extensoes_permitidas:
        raise HTTPException(
            status_code=400,
            detail="Formato de imagem não permitido. Use JPG, JPEG, PNG ou WEBP."
        )

    novo_nome = f"{uuid4().hex}{extensao}"
    caminho_novo = UPLOAD_DIR / novo_nome

    conteudo = await foto.read()

    with open(caminho_novo, "wb") as arquivo:
        arquivo.write(conteudo)

    foto_antiga = animal.foto
    animal.foto = f"/uploads/animais/{novo_nome}"

    db.add(animal)
    db.commit()
    db.refresh(animal)

    if foto_antiga:
        caminho_antigo = Path(foto_antiga.lstrip("/"))

        if caminho_antigo.exists():
            try:
                caminho_antigo.unlink()
            except Exception as erro:
                logger.warning(
                    f"Não foi possível excluir a foto antiga: {erro}"
                )

    logger.info(f"Foto do animal {animal_id} atualizada com sucesso")
    return animal

@app.delete("/api/animals/{animal_id}", status_code=status.HTTP_204_NO_CONTENT)
def excluir_animal(
    animal_id: int,
    db: Session = Depends(get_session),
    ong: dict = Depends(exigir_ong),
):
    logger.info(f"Tentativa de excluir animal {animal_id} pela ONG: {ong['id']}")
    
    animal = db.get(Animal, animal_id)
    if not animal:
        logger.warning(f"Animal não encontrado para exclusão: {animal_id}")
        raise HTTPException(status_code=404, detail="Animal não encontrado")
    if animal.ong_id != ong["id"]:
        logger.warning(f"Tentativa de excluir animal de outra ONG: {animal_id}")
        raise HTTPException(status_code=403, detail="Animal não pertence à sua ONG")

    db.delete(animal)
    db.commit()
    logger.info(f"Animal excluído com sucesso: {animal_id}")
    return None


# ================= ADOÇÃO =================

@app.post("/api/animals/{animal_id}/adopt")
def solicitar_adocao(
    animal_id: int,
    dados: AdocaoSolicitar,
    db: Session = Depends(get_session),
    usuario: dict = Depends(exigir_usuario),
):
    logger.info(f"Tentativa de solicitar adoção do animal {animal_id} pelo usuário: {usuario['id']}")
    
    animal = db.get(Animal, animal_id)
    if not animal:
        logger.warning(f"Animal não encontrado para adoção: {animal_id}")
        raise HTTPException(status_code=404, detail="Animal não encontrado")
    
    if animal.status != "Disponível":
        logger.warning(f"Tentativa de adotar animal não disponível: {animal_id}")
        raise HTTPException(status_code=400, detail="Animal não está disponível para adoção")

    ja_pendente = db.exec(
        select(Adocao).where(
            Adocao.animal_id == animal_id,
            Adocao.usuario_id == usuario["id"],
            Adocao.status == "Pendente",
        )
    ).first()
    if ja_pendente:
        logger.warning(f"Usuário {usuario['id']} já tem solicitação pendente para o animal {animal_id}")
        raise HTTPException(status_code=400, detail="Você já tem uma solicitação pendente para este animal")

    nova_adocao = Adocao(
        usuario_id=usuario["id"],
        animal_id=animal_id,
        data=date.today(),
        status="Pendente",
    )
    db.add(nova_adocao)
    db.commit()
    db.refresh(nova_adocao)

    formulario = FormularioAdocao(
        adocao_id=nova_adocao.id,
        telefone=dados.telefone,
        endereco=dados.endereco,
        cpf=dados.cpf,
        rg=dados.rg,
        motivo=dados.motivo,
    )
    db.add(formulario)
    db.commit()

    logger.info(f"Solicitação de adoção criada: {nova_adocao.id}")
    return {"mensagem": "Solicitação enviada com sucesso!"}


@app.get("/api/adoptions/mine", response_model=List[AdocaoRead])
def minhas_adocoes(
    db: Session = Depends(get_session),
    usuario: dict = Depends(exigir_usuario),
):
    logger.info(f"Listando adoções do usuário: {usuario['id']}")
    
    # Buscar adoções com os animais em uma única query
    adocoes = db.exec(
        select(Adocao).where(Adocao.usuario_id == usuario["id"])
    ).all()

    resultado = []
    for adocao in adocoes:
        animal = db.get(Animal, adocao.animal_id)
        if animal:
            resultado.append(
                AdocaoRead(id=adocao.id, animal=animal, status=adocao.status, data=adocao.data)
            )
    
    return resultado


@app.get("/api/adoptions/requests", response_model=List[SolicitacaoRead])
def solicitacoes_da_ong(
    db: Session = Depends(get_session),
    ong: dict = Depends(exigir_ong),
):
    logger.info(f"Listando solicitações da ONG: {ong['id']}")
    
    # Buscar todas as adoções com animais e usuários
    solicitacoes = db.exec(select(Adocao)).all()

    resultado = []
    for s in solicitacoes:
        animal = db.get(Animal, s.animal_id)
        if not animal or animal.ong_id != ong["id"]:
            continue
        usuario = db.get(User, s.usuario_id)
        if usuario:
            formulario = db.exec(
                select(FormularioAdocao).where(FormularioAdocao.adocao_id == s.id)
            ).first()
            resultado.append(
                SolicitacaoRead(
                    id=s.id,
                    animal=animal,
                    usuario=usuario,
                    status=s.status,
                    formulario=formulario,
                )
            )
    
    return resultado


@app.post("/api/adoptions/{adocao_id}/approve")
def aprovar_adocao(
    adocao_id: int,
    db: Session = Depends(get_session),
    ong: dict = Depends(exigir_ong),
):
    logger.info(f"Tentativa de aprovar adoção {adocao_id} pela ONG: {ong['id']}")
    
    adocao = db.get(Adocao, adocao_id)
    if not adocao:
        logger.warning(f"Solicitação não encontrada: {adocao_id}")
        raise HTTPException(status_code=404, detail="Solicitação não encontrada")

    animal = db.get(Animal, adocao.animal_id)
    if animal.ong_id != ong["id"]:
        logger.warning(f"Tentativa de aprovar solicitação de outra ONG: {adocao_id}")
        raise HTTPException(status_code=403, detail="Solicitação não pertence à sua ONG")

    if adocao.status != "Pendente":
        logger.warning(f"Tentativa de aprovar solicitação já processada: {adocao_id}")
        raise HTTPException(status_code=400, detail="Solicitação já foi processada")

    adocao.status = "Aprovada"
    animal.status = "Adotado"
    db.add(adocao)
    db.add(animal)

    outras_pendentes = db.exec(
        select(Adocao).where(
            Adocao.animal_id == animal.id,
            Adocao.id != adocao.id,
            Adocao.status == "Pendente",
        )
    ).all()
    for outra in outras_pendentes:
        outra.status = "Recusada"
        db.add(outra)
    if outras_pendentes:
        logger.info(
            f"{len(outras_pendentes)} outra(s) solicitação(ões) pendente(s) do animal {animal.id} "
            f"recusada(s) automaticamente após aprovação de {adocao.id}"
        )
    db.commit()

    logger.info(f"Adoção aprovada: {adocao_id}")
    return {"mensagem": "Solicitação aprovada"}


@app.post("/api/adoptions/{adocao_id}/reject")
def recusar_adocao(
    adocao_id: int,
    db: Session = Depends(get_session),
    ong: dict = Depends(exigir_ong),
):
    logger.info(f"Tentativa de recusar adoção {adocao_id} pela ONG: {ong['id']}")
    
    adocao = db.get(Adocao, adocao_id)
    if not adocao:
        logger.warning(f"Solicitação não encontrada: {adocao_id}")
        raise HTTPException(status_code=404, detail="Solicitação não encontrada")

    animal = db.get(Animal, adocao.animal_id)
    if animal.ong_id != ong["id"]:
        logger.warning(f"Tentativa de recusar solicitação de outra ONG: {adocao_id}")
        raise HTTPException(status_code=403, detail="Solicitação não pertence à sua ONG")

    if adocao.status != "Pendente":
        logger.warning(f"Tentativa de recusar solicitação já processada: {adocao_id}")
        raise HTTPException(status_code=400, detail="Solicitação já foi processada")

    adocao.status = "Recusada"
    animal.status = "Disponível"
    db.add(adocao)
    db.add(animal)
    db.commit()

    logger.info(f"Adoção recusada: {adocao_id}")
    return {"mensagem": "Solicitação recusada"}


# ================= VOLUNTÁRIOS =================

@app.post("/api/atividades", response_model=AtividadeRead, status_code=status.HTTP_201_CREATED)
def cadastrar_atividade(
    dados: AtividadeCreate,
    db: Session = Depends(get_session),
    ong: dict = Depends(exigir_ong),
):
    logger.info(
        f"ONG {ong['id']} tentando cadastrar atividade"
    )

    atividade = Atividade(
    titulo=dados.titulo,
    descricao=dados.descricao,
    dias=dados.dias,
    horario=dados.horario,
    detalhes=dados.detalhes,
    vagas=dados.vagas,
    ong_id=ong["id"],
    )

    db.add(atividade)
    db.commit()
    db.refresh(atividade)

    logger.info(
        f"Atividade cadastrada: {atividade.id}"
    )

    return AtividadeRead(
    id=atividade.id,
    titulo=atividade.titulo,
    descricao=atividade.descricao,
    dias=atividade.dias,
    horario=atividade.horario,
    detalhes=atividade.detalhes,
    vagas=atividade.vagas,
    ong_id=atividade.ong_id,
    ong_nome=ong["nome"],
    )


@app.put("/api/atividades/{atividade_id}", response_model=AtividadeRead)
def editar_atividade(
    atividade_id: int,
    dados: AtividadeUpdate,
    db: Session = Depends(get_session),
    ong: dict = Depends(exigir_ong),
):
    logger.info(
        f"ONG {ong['id']} tentando editar "
        f"a atividade {atividade_id}"
    )

    atividade = db.get(
        Atividade,
        atividade_id,
    )

    if not atividade:
        raise HTTPException(
            status_code=404,
            detail="Atividade não encontrada.",
        )

    if atividade.ong_id != ong["id"]:
        logger.warning(
            f"ONG {ong['id']} tentou editar "
            f"a atividade {atividade_id} "
            f"de outra ONG."
        )

        raise HTTPException(
            status_code=403,
            detail="Você não pode editar esta atividade.",
        )

    dados_atualizados = dados.model_dump(
        exclude_unset=True
    )

    for campo, valor in dados_atualizados.items():
        setattr(
            atividade,
            campo,
            valor
        )

    db.add(atividade)
    db.commit()
    db.refresh(atividade)

    logger.info(
        f"Atividade {atividade_id} editada "
        f"com sucesso pela ONG {ong['id']}"
    )

    return AtividadeRead(
        id=atividade.id,
        titulo=atividade.titulo,
        descricao=atividade.descricao,
        dias=atividade.dias,
        horario=atividade.horario,
        detalhes=atividade.detalhes,
        vagas=atividade.vagas,
        ong_id=atividade.ong_id,
        ong_nome=ong["nome"],
    )


@app.delete("/api/atividades/{atividade_id}", status_code=status.HTTP_204_NO_CONTENT)
def excluir_atividade(
    atividade_id: int,
    db: Session = Depends(get_session),
    ong: dict = Depends(exigir_ong),
):
    logger.info(
        f"Tentativa de excluir atividade {atividade_id} "
        f"pela ONG: {ong['id']}"
    )

    atividade = db.get(Atividade, atividade_id)

    if not atividade:
        raise HTTPException(
            status_code=404,
            detail="Atividade não encontrada"
        )

    if atividade.ong_id != ong["id"]:
        raise HTTPException(
            status_code=403,
            detail="Atividade não pertence à sua ONG"
        )

    db.exec(
        delete(InscricaoAtividade).where(
            InscricaoAtividade.atividade_id == atividade_id
        )
    )

    db.delete(atividade)
    db.commit()
    logger.info(
        f"Atividade {atividade_id} excluída com sucesso"
    )

    return None


@app.get("/api/atividades", response_model=List[AtividadeRead])
def listar_atividades(
    db: Session = Depends(get_session),
):
    logger.info(
        "Listando atividades de voluntariado"
    )

    atividades = db.exec(
        select(Atividade)
    ).all()

    resultado = []

    for atividade in atividades:

        ong = db.get(
            Ong,
            atividade.ong_id,
        )

        if not ong:
            continue

        resultado.append(
           AtividadeRead(
                id=atividade.id,
                titulo=atividade.titulo,
                descricao=atividade.descricao,
                dias=atividade.dias,
                horario=atividade.horario,
                detalhes=atividade.detalhes,
                vagas=atividade.vagas,
                ong_id=atividade.ong_id,
                ong_nome=ong.nome,
            )
        )

    return resultado


@app.get("/api/atividades/minhas", response_model=List[MinhaAtividadeRead])
def minhas_atividades_voluntario(
    db: Session = Depends(get_session),
    usuario: dict = Depends(exigir_usuario),
):
    if usuario["tipo"] != "voluntario":
        raise HTTPException(
            status_code=403,
            detail="Apenas voluntários podem acessar suas atividades.",
        )

    inscricoes = db.exec(
        select(InscricaoAtividade).where(
            InscricaoAtividade.voluntario_id == usuario["id"]
        )
    ).all()

    resultado = []

    for inscricao in inscricoes:

        atividade = db.get(
            Atividade,
            inscricao.atividade_id,
        )

        if not atividade:
            continue

        ong = db.get(
            Ong,
            atividade.ong_id,
        )

        if not ong:
            continue

        resultado.append(
            MinhaAtividadeRead(
                id=inscricao.id,
                atividade_id=atividade.id,
                titulo=atividade.titulo,
                descricao=atividade.descricao,
                dias=atividade.dias,
                horario=atividade.horario,
                detalhes=atividade.detalhes,
                vagas=atividade.vagas,
                ong_id=atividade.ong_id,
                ong_nome=ong.nome,
                status=inscricao.status,
                data_inscricao=inscricao.data_inscricao,
            )
        )

    return resultado


@app.get("/api/atividades/minhas-ong", response_model=List[AtividadeRead])
def minhas_atividades_ong(
    db: Session = Depends(get_session),
    ong: dict = Depends(exigir_ong),
):
    atividades = db.exec(
        select(Atividade).where(
            Atividade.ong_id == ong["id"]
        )
    ).all()

    resultado = []

    for atividade in atividades:

        resultado.append(
            AtividadeRead(
                id=atividade.id,
                titulo=atividade.titulo,
                descricao=atividade.descricao,
                dias=atividade.dias,
                horario=atividade.horario,
                detalhes=atividade.detalhes,
                vagas=atividade.vagas,
                ong_id=atividade.ong_id,
                ong_nome=ong["nome"],
            )
        )

    return resultado


@app.get("/api/atividades/{atividade_id}", response_model=AtividadeRead)
def detalhes_atividade(
    atividade_id: int,
    db: Session = Depends(get_session),
):
    atividade = db.get(
        Atividade,
        atividade_id,
    )

    if not atividade:
        raise HTTPException(
            status_code=404,
            detail="Atividade não encontrada",
        )

    ong = db.get(
        Ong,
        atividade.ong_id,
    )

    if not ong:
        raise HTTPException(
            status_code=404,
            detail="ONG da atividade não encontrada",
        )

    return AtividadeRead(
        id=atividade.id,
        titulo=atividade.titulo,
        descricao=atividade.descricao,
        dias=atividade.dias,
        horario=atividade.horario,
        detalhes=atividade.detalhes,
        vagas=atividade.vagas,
        ong_id=atividade.ong_id,
        ong_nome=ong.nome,
        ong_endereco=ong.endereco,
        ong_contato=ong.contato,
    )


@app.post("/api/atividades/{atividade_id}/inscricao", response_model=InscricaoAtividadeRead, status_code=status.HTTP_201_CREATED)
def inscrever_voluntario(
    atividade_id: int,
    dados: InscricaoAtividadeCreate,
    db: Session = Depends(get_session),
    usuario: dict = Depends(exigir_usuario),
):
    logger.info(
        f"Usuário {usuario['id']} tentando se inscrever "
        f"na atividade {atividade_id}"
    )

    if usuario["tipo"] != "voluntario":
        raise HTTPException(
            status_code=403,
            detail=(
                "Apenas usuários cadastrados como "
                "voluntários podem se inscrever."
            ),
        )

    atividade = db.get(
        Atividade,
        atividade_id,
    )

    if not atividade:
        raise HTTPException(
            status_code=404,
            detail="Atividade não encontrada",
        )

    inscricao_existente = db.exec(
        select(InscricaoAtividade).where(
            InscricaoAtividade.atividade_id == atividade_id,
            InscricaoAtividade.voluntario_id == usuario["id"],
        )
    ).first()

    if inscricao_existente:
        raise HTTPException(
            status_code=400,
            detail="Você já está inscrito nesta atividade.",
        )

    inscricoes = db.exec(
        select(InscricaoAtividade).where(
            InscricaoAtividade.atividade_id == atividade_id,
            InscricaoAtividade.status != "Recusada",
        )
    ).all()

    if len(inscricoes) >= atividade.vagas:
        raise HTTPException(
            status_code=400,
            detail="Não há mais vagas disponíveis.",
        )

    inscricao = InscricaoAtividade(
        atividade_id=atividade_id,
        voluntario_id=usuario["id"],
        telefone=dados.telefone,
        motivo=dados.motivo,
        status="Pendente",
    )

    db.add(inscricao)
    db.commit()
    db.refresh(inscricao)

    voluntario = db.get(
        User,
        usuario["id"],
    )

    logger.info(
        f"Inscrição criada: {inscricao.id}"
    )

    return InscricaoAtividadeRead(
        id=inscricao.id,
        atividade_id=atividade_id,
        voluntario_id=usuario["id"],
        voluntario_nome=usuario["nome"],
        voluntario_email=voluntario.email,
        telefone=inscricao.telefone,
        motivo=inscricao.motivo,
        data_inscricao=inscricao.data_inscricao,
        status=inscricao.status,
    )


@app.get("/api/atividades/{atividade_id}/inscricoes", response_model=List[InscricaoAtividadeRead])
def listar_inscricoes_atividade(
    atividade_id: int,
    db: Session = Depends(get_session),
    ong: dict = Depends(exigir_ong),
):
    atividade = db.get(
        Atividade,
        atividade_id,
    )

    if not atividade:
        raise HTTPException(
            status_code=404,
            detail="Atividade não encontrada",
        )

    if atividade.ong_id != ong["id"]:
        raise HTTPException(
            status_code=403,
            detail=(
                "Você não pode visualizar "
                "as inscrições desta atividade."
            ),
        )

    inscricoes = db.exec(
        select(InscricaoAtividade).where(
            InscricaoAtividade.atividade_id == atividade_id
        )
    ).all()

    resultado = []

    for inscricao in inscricoes:

        voluntario = db.get(
            User,
            inscricao.voluntario_id,
        )

        if not voluntario:
            continue

        resultado.append(
            InscricaoAtividadeRead(
                id=inscricao.id,
                atividade_id=inscricao.atividade_id,
                voluntario_id=inscricao.voluntario_id,
                voluntario_nome=voluntario.nome,
                voluntario_email=voluntario.email,
                telefone=inscricao.telefone,
                motivo=inscricao.motivo,
                data_inscricao=inscricao.data_inscricao,
                status=inscricao.status,
            )
        )

    return resultado


@app.put("/api/inscricoes-atividade/{inscricao_id}/status")
def alterar_status_inscricao_atividade(
    inscricao_id: int,
    status_novo: str,
    db: Session = Depends(get_session),
    ong: dict = Depends(exigir_ong),
):
    if status_novo not in [
        "Pendente",
        "Aprovada",
        "Recusada",
    ]:
        raise HTTPException(
            status_code=400,
            detail="Status inválido.",
        )

    inscricao = db.get(
        InscricaoAtividade,
        inscricao_id,
    )

    if not inscricao:
        raise HTTPException(
            status_code=404,
            detail="Inscrição não encontrada.",
        )

    atividade = db.get(
        Atividade,
        inscricao.atividade_id,
    )

    if not atividade:
        raise HTTPException(
            status_code=404,
            detail="Atividade não encontrada.",
        )

    if atividade.ong_id != ong["id"]:
        raise HTTPException(
            status_code=403,
            detail="Você não pode alterar esta inscrição.",
        )

    inscricao.status = status_novo

    db.add(inscricao)
    db.commit()
    db.refresh(inscricao)

    return {
        "mensagem": "Status atualizado com sucesso.",
        "status": inscricao.status,
    }


# ================= DOAÇÕES =================
#
# Não há integração com nenhum gateway de pagamento real. O código de
# pagamento e o link gerados são fictícios (ambiente de teste do projeto)
# e a confirmação de pagamento é apenas simulada pelo próprio doador.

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


def montar_doacao_read(doacao: Doacao, ong_nome: str) -> DoacaoRead:
    return DoacaoRead(
        id=doacao.id,
        ong_id=doacao.ong_id,
        ong_nome=ong_nome,
        valor=doacao.valor,
        metodo=doacao.metodo,
        status=doacao.status,
        codigo_pagamento=doacao.codigo_pagamento,
        link_pagamento=doacao.link_pagamento,
        qr_code_base64=gerar_qr_code_base64(doacao.codigo_pagamento),
        nome_doador=doacao.nome_doador,
        data_criacao=doacao.data_criacao,
    )


@app.post("/api/doacoes", response_model=DoacaoRead, status_code=status.HTTP_201_CREATED)
def criar_doacao(
    dados: DoacaoCreate,
    request: Request,
    db: Session = Depends(get_session),
):
    """Inicia uma doação: qualquer pessoa pode doar, logada ou não."""
    logger.info(f"Nova doação sendo iniciada para a ONG {dados.ong_id}")

    ong = db.get(Ong, dados.ong_id)
    if not ong:
        logger.warning(f"Tentativa de doação para ONG inexistente: {dados.ong_id}")
        raise HTTPException(status_code=404, detail="ONG não encontrada")

    usuario = usuario_logado(request)
    nome_doador = dados.nome_doador or (usuario["nome"] if usuario else None) or "Doador anônimo"

    doacao = Doacao(
        ong_id=dados.ong_id,
        usuario_id=usuario["id"] if usuario else None,
        nome_doador=nome_doador,
        valor=dados.valor,
        metodo="Pix",
        status="Pendente",
    )
    db.add(doacao)
    db.commit()
    db.refresh(doacao)

    codigo, link = gerar_dados_pagamento_fake(doacao.id)
    doacao.codigo_pagamento = codigo
    doacao.link_pagamento = link
    db.add(doacao)
    db.commit()
    db.refresh(doacao)

    logger.info(f"Doação criada: {doacao.id} - R${doacao.valor:.2f} para a ONG {ong.id}")
    return montar_doacao_read(doacao, ong.nome)


@app.get("/api/doacoes/minhas", response_model=List[DoacaoRead])
def minhas_doacoes(
    db: Session = Depends(get_session),
    usuario: dict = Depends(exigir_usuario),
):
    logger.info(f"Listando doações do usuário: {usuario['id']}")

    doacoes = db.exec(
        select(Doacao)
        .where(Doacao.usuario_id == usuario["id"])
        .order_by(Doacao.data_criacao.desc())
    ).all()

    resultado = []
    for doacao in doacoes:
        ong = db.get(Ong, doacao.ong_id)
        resultado.append(montar_doacao_read(doacao, ong.nome if ong else "ONG"))
    return resultado


@app.get("/api/doacoes/recebidas", response_model=List[DoacaoRead])
def doacoes_recebidas(
    db: Session = Depends(get_session),
    ong: dict = Depends(exigir_ong),
):
    logger.info(f"Listando doações recebidas pela ONG: {ong['id']}")

    doacoes = db.exec(
        select(Doacao)
        .where(Doacao.ong_id == ong["id"])
        .order_by(Doacao.data_criacao.desc())
    ).all()

    return [montar_doacao_read(doacao, ong["nome"]) for doacao in doacoes]


@app.get("/api/doacoes/{doacao_id}", response_model=DoacaoRead)
def detalhes_doacao(doacao_id: int, db: Session = Depends(get_session)):
    """Público: permite reabrir a página de pagamento a partir do link gerado."""
    doacao = db.get(Doacao, doacao_id)
    if not doacao:
        raise HTTPException(status_code=404, detail="Doação não encontrada")

    ong = db.get(Ong, doacao.ong_id)
    return montar_doacao_read(doacao, ong.nome if ong else "ONG")


@app.post("/api/doacoes/{doacao_id}/confirmar", response_model=DoacaoConfirmarResponse)
def confirmar_doacao(doacao_id: int, db: Session = Depends(get_session)):
    """Simula a confirmação do pagamento (não há gateway real integrado)."""
    doacao = db.get(Doacao, doacao_id)
    if not doacao:
        raise HTTPException(status_code=404, detail="Doação não encontrada")

    if doacao.status == "Paga":
        return DoacaoConfirmarResponse(mensagem="Esta doação já havia sido confirmada.", status=doacao.status)

    doacao.status = "Paga"
    db.add(doacao)
    db.commit()

    logger.info(f"Doação confirmada (simulação): {doacao_id}")
    return DoacaoConfirmarResponse(
        mensagem="Pagamento confirmado com sucesso! Muito obrigado pela doação.",
        status=doacao.status,
    )
