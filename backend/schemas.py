from datetime import date, datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict, EmailStr, Field, validator

# ================= USUÁRIOS =================

class UserCreate(BaseModel):
    nome: str = Field(min_length=2, max_length=100)
    email: EmailStr
    senha: str = Field(min_length=6)
    tipo: str  # "voluntario" | "adotante"
    
    @validator('tipo')
    def tipo_valido(cls, v):
        if v not in ["voluntario", "adotante"]:
            raise ValueError('Tipo deve ser "voluntario" ou "adotante"')
        return v


class UserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    nome: str
    email: str
    tipo: str


class LoginUsuario(BaseModel):
    email: EmailStr
    senha: str


# ================= ONGS =================

class OngCreate(BaseModel):
    nome: str = Field(min_length=2, max_length=200)
    cnpj: str
    endereco: Optional[str] = None
    contato: Optional[str] = None
    senha: str = Field(min_length=6)
    
    @validator('cnpj')
    def cnpj_valido(cls, v):
        cnpj_clean = ''.join(filter(str.isdigit, v))
        if len(cnpj_clean) != 14:
            raise ValueError('CNPJ deve ter 14 dígitos')
        return cnpj_clean


class OngRead(BaseModel):
    id: int
    nome: str
    cnpj: str
    endereco: Optional[str] = None
    contato: Optional[str] = None


class LoginOng(BaseModel):
    cnpj: str
    senha: str


# ================= SESSÃO / AUTENTICAÇÃO =================

class MeResponse(BaseModel):
    autenticado: bool = False
    tipo_sessao: Optional[str] = None
    id: Optional[int] = None
    nome: Optional[str] = None
    tipo_usuario: Optional[str] = None
    foto: Optional[str] = None
    endereco: Optional[str] = None
    contato: Optional[str] = None

# ================= ANIMAIS =================

class AnimalCreate(BaseModel):
    nome: str = Field(min_length=1, max_length=100)
    especie: str = Field(min_length=1, max_length=50)
    raca: Optional[str] = Field(None, max_length=50)
    idade: Optional[int] = None
    unidade_idade: Optional[str] = None
    sexo: Optional[str] = None
    descricao: Optional[str] = Field(None, max_length=500)
    
    @validator('idade')
    def idade_positiva(cls, v):
        if v is not None and v < 0:
            raise ValueError('Idade deve ser um número positivo')
        return v
    
    @validator('sexo')
    def sexo_valido(cls, v):
        if v is not None and v not in ['Macho', 'Fêmea', 'Outro']:
            raise ValueError('Sexo deve ser "Macho", "Fêmea" ou "Outro"')
        return v


class AnimalUpdate(BaseModel):
    nome: Optional[str] = Field(None, min_length=1, max_length=100)
    especie: Optional[str] = Field(None, min_length=1, max_length=50)
    raca: Optional[str] = Field(None, max_length=50)
    idade: Optional[int] = None
    unidade_idade: Optional[str] = None
    sexo: Optional[str] = None
    descricao: Optional[str] = Field(None, max_length=500)
    status: Optional[str] = None
    
    @validator('idade')
    def idade_positiva(cls, v):
        if v is not None and v < 0:
            raise ValueError('Idade deve ser um número positivo')
        return v
    
    @validator('sexo')
    def sexo_valido(cls, v):
        if v is not None and v not in ['Macho', 'Fêmea', 'Outro']:
            raise ValueError('Sexo deve ser "Macho", "Fêmea" ou "Outro"')
        return v
    
    @validator('status')
    def status_valido(cls, v):
        if v is not None and v not in ['Disponível', 'Em processo de adoção', 'Adotado']:
            raise ValueError('Status inválido')
        return v


class AnimalRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    nome: str
    especie: str
    raca: Optional[str] = None
    idade: Optional[int] = None
    unidade_idade: Optional[str] = None
    sexo: Optional[str] = None
    descricao: Optional[str] = None
    status: str
    ong_id: int
    ong_nome: Optional[str] = None
    foto: Optional[str] = None

# ================= ADOÇÃO =================

class AdocaoSolicitar(BaseModel):
    telefone: str = Field(min_length=10, max_length=20)
    endereco: str = Field(min_length=5, max_length=200)
    cpf: str
    rg: str
    motivo: str = Field(min_length=10, max_length=500)
    
    @validator('cpf')
    def cpf_valido(cls, v):
        cpf_clean = ''.join(filter(str.isdigit, v))
        if len(cpf_clean) != 11:
            raise ValueError('CPF deve ter 11 dígitos')
        return cpf_clean


class AdocaoRead(BaseModel):
    id: int
    animal: AnimalRead
    status: str
    data: date


class FormularioAdocaoRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    telefone: str
    endereco: str
    cpf: str
    rg: str
    motivo: str


class SolicitacaoRead(BaseModel):
    id: int
    animal: AnimalRead
    usuario: UserRead
    status: str
    formulario: Optional[FormularioAdocaoRead] = None


# ================= VOLUNTARIADO =================

class AtividadeCreate(BaseModel):
    titulo: str = Field(min_length=3, max_length=150)
    descricao: str = Field(min_length=5, max_length=1000)
    dias: str = Field(min_length=5, max_length=100)
    horario: str = Field(min_length=5, max_length=100)
    detalhes: Optional[str] = Field(default=None, max_length=3000)
    vagas: int = Field(gt=0, le=1000 )

class AtividadeUpdate(BaseModel):
    titulo: Optional[str] = Field(
        None,
        min_length=3,
        max_length=150
    )

    descricao: Optional[str] = Field(
        None,
        min_length=5,
        max_length=1000
    )

    dias: Optional[str] = Field(
        None,
        min_length=5,
        max_length=100
    )

    horario: Optional[str] = Field(
        None,
        min_length=5,
        max_length=100
    )

    detalhes: Optional[str] = Field(
        None,
        max_length=3000
    )

    vagas: Optional[int] = Field(
        None,
        gt=0,
        le=1000
    )

class AtividadeRead(BaseModel):
    id: int
    titulo: str
    descricao: str
    dias: str
    horario: str
    ong_endereco: Optional[str] = None
    ong_contato: Optional[str] = None
    detalhes: Optional[str] = None
    vagas: int
    ong_id: int
    ong_nome: str


class InscricaoAtividadeCreate(BaseModel):
    telefone: str = Field(min_length=10, max_length=20)
    motivo: str = Field(min_length=5, max_length=1000)


class InscricaoAtividadeRead(BaseModel):
    id: int
    atividade_id: int
    voluntario_id: int
    voluntario_nome: str
    voluntario_email: str
    telefone: str
    motivo: str
    data_inscricao: datetime
    status: str


class MinhaAtividadeRead(BaseModel):
    id: int
    atividade_id: int
    titulo: str
    descricao: str
    dias: str
    horario: str
    detalhes: Optional[str] = None
    vagas: int
    ong_id: int
    ong_nome: str
    status: str
    data_inscricao: datetime


# ================= DOAÇÕES =================

class DoacaoCreate(BaseModel):
    ong_id: int
    valor: float = Field(gt=0, le=100000)
    nome_doador: Optional[str] = Field(None, max_length=100)


class DoacaoRead(BaseModel):
    id: int
    ong_id: int
    ong_nome: str
    valor: float
    metodo: str
    status: str
    codigo_pagamento: str
    link_pagamento: str
    qr_code_base64: str
    nome_doador: Optional[str] = None
    data_criacao: datetime


class DoacaoConfirmarResponse(BaseModel):
    mensagem: str
    status: str
