"""Leitura dos arquivos do aplicativo e formatação de números em português."""
import json
from pathlib import Path

import streamlit as st

from fornada import leitura, previsao
from fornada.modelo import Modelo

RAIZ = Path(__file__).parent
SEMANA = ["segunda", "terça", "quarta", "quinta", "sexta", "sábado", "domingo"]
BASES = {"rede": "Rede alemã, 35 lojas", "francesa": "Padaria francesa", "restaurante": "Restaurante de pratos prontos"}
REGRAS = {"semana_passada": "Repetir a semana passada", "media4": "Média das 4 semanas", "media4_ritmo": "Média das 4 semanas, corrigida pelo ritmo"}


def n(v: float, casas: int = 0) -> str:
    return f"{v:,.{casas}f}".replace(",", " ").replace(".", ",").replace(" ", ".").replace("-", "−")


def pct(v: float, casas: int = 0) -> str:
    """v já em porcentagem."""
    return f"{n(v, casas)}%"


def data(d, semana: bool = True) -> str:
    return (f"{SEMANA[d.weekday()]}, " if semana else "") + f"{d:%d/%m/%Y}"


def relatorio(nome: str) -> dict:
    return json.loads((RAIZ / "relatorios" / f"{nome}.json").read_text(encoding="utf-8"))


@st.cache_resource(show_spinner=False)
def modelo() -> Modelo:
    return Modelo(RAIZ / "modelos" / "app")


@st.cache_data(show_spinner=False, max_entries=6)
def ler(conteudo: bytes, nome: str):
    return leitura.ler(conteudo, nome)


@st.cache_resource(show_spinner=False, max_entries=12)
def aprender(chave: str, _b: dict):
    """Ajuste à loja e conferência dos últimos dias. A chave identifica o arquivo, a loja e os feriados."""
    return previsao.aprender(modelo(), _b)
