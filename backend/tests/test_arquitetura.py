"""Garante a separação em 4 camadas:

    routers (HTTP)  ->  servicos (regras)  ->  repositorios (consultas)  ->  models/banco

Cada teste lê os imports dos arquivos e falha se uma camada "pular" a outra.
"""
import ast
from pathlib import Path

BACKEND = Path(__file__).resolve().parent.parent


def _imports(pasta: str) -> dict:
    resultado = {}
    for arquivo in (BACKEND / pasta).glob("*.py"):
        arvore = ast.parse(arquivo.read_text(encoding="utf-8"))
        modulos = []
        for no in ast.walk(arvore):
            if isinstance(no, ast.Import):
                modulos += [alias.name for alias in no.names]
            elif isinstance(no, ast.ImportFrom):
                modulos.append(("." * no.level) + (no.module or ""))
        resultado[arquivo.name] = modulos
    return resultado


def _proibidos(pasta: str, proibidos: tuple) -> list:
    return [
        f"{pasta}/{arquivo}: importa '{modulo}'"
        for arquivo, modulos in _imports(pasta).items()
        for modulo in modulos
        if any(modulo == p or modulo.startswith(p + ".") for p in proibidos)
    ]


def test_routers_nao_acessam_banco_nem_repositorios():
    violacoes = _proibidos(
        "routers",
        ("sqlmodel", "sqlalchemy", "..models", "..repositorios", "..database"),
    )
    assert violacoes == []


def test_servicos_nao_conhecem_http_nem_sql():
    violacoes = _proibidos(
        "servicos",
        ("fastapi", "starlette", "sqlmodel", "sqlalchemy", "..routers", "..database"),
    )
    assert violacoes == []


def test_repositorios_so_fazem_acesso_a_dados():
    violacoes = _proibidos(
        "repositorios",
        ("fastapi", "starlette", "..servicos", "..routers", "..dependencias"),
    )
    assert violacoes == []