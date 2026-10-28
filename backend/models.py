from datetime import date, datetime, timezone
from typing import Optional

from sqlmodel import Field, SQLModel


class User(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    nome: str
    email: str
    senha: str
    tipo: str
    foto: Optional[str] = None


class Ong(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    nome: str
    cnpj: str
    endereco: Optional[str] = None
    contato: Optional[str] = None
    senha: str
    foto: Optional[str] = None


class Animal(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    nome: str
    especie: str
    raca: Optional[str] = None
    idade: Optional[int] = None
    unidade_idade: Optional[str] = None
    sexo: Optional[str] = None
    descricao: Optional[str] = None
    status: str = "Disponível"
    ong_id: int = Field(foreign_key="ong.id")
    foto: Optional[str] = None


class Adocao(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    usuario_id: int = Field(foreign_key="user.id")
    animal_id: int = Field(foreign_key="animal.id")
    data: date
    status: str


class FormularioAdocao(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    adocao_id: int = Field(foreign_key="adocao.id")
    telefone: str
    endereco: str
    cpf: str
    rg: str
    motivo: str


class Atividade(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    titulo: str
    descricao: str
    dias: str
    horario: str
    detalhes: Optional[str] = None
    vagas: int
    ong_id: int = Field(foreign_key="ong.id")


class InscricaoAtividade(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    atividade_id: int = Field(foreign_key="atividade.id")
    voluntario_id: int = Field(foreign_key="user.id")
    telefone: str
    motivo: str
    data_inscricao: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    status: str = "Pendente"


class Doacao(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    ong_id: int = Field(foreign_key="ong.id")
    usuario_id: Optional[int] = Field(default=None, foreign_key="user.id")
    nome_doador: Optional[str] = None
    valor: float
    metodo: str = "Pix"
    status: str = "Pendente"  
    codigo_pagamento: str = ""
    link_pagamento: str = ""
    data_criacao: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
