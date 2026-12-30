"""Abre todas as páginas e percorre as opções da ficha."""
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

RAIZ = Path(__file__).parents[1]


def abrir(pagina: str = "") -> AppTest:
    app = AppTest.from_file(str(RAIZ / "app.py"), default_timeout=90).run()
    if pagina:
        app.switch_page(f"paginas/{pagina}.py").run()
    assert not app.exception
    return app


def test_ficha_com_os_exemplos():
    app = abrir()
    app.slider(key="nivel").set_value(95).run()
    assert not app.exception
    app.selectbox(key="modo_Exemplo simulado").select("Pelo maior lucro esperado").run()
    assert not app.exception
    dia = next(s for s in app.selectbox if s.key.startswith("dia_"))
    dia.select_index(6).run()
    assert not app.exception


@pytest.mark.parametrize("fonte", ["Loja real da Alemanha", "Meu arquivo"])
def test_outras_fontes(fonte):
    app = AppTest.from_file(str(RAIZ / "app.py"), default_timeout=90)
    app.session_state["guardado"] = {"fonte": fonte}
    app.run()
    assert not app.exception


@pytest.mark.parametrize("arquivo", ["exemplo_padaria_rotisseria.xlsx", "exemplo_venda_por_hora.csv", "exemplo_loja_real_alemanha.csv"])
def test_arquivo_enviado(arquivo):
    app = AppTest.from_file(str(RAIZ / "app.py"), default_timeout=90)
    app.session_state["guardado"] = {"fonte": "Meu arquivo", "arquivo": ((RAIZ / "dados_app" / arquivo).read_bytes(), arquivo)}
    app.run()
    assert not app.exception and not app.error


def test_arquivo_ruim_avisa():
    app = AppTest.from_file(str(RAIZ / "app.py"), default_timeout=90)
    app.session_state["guardado"] = {"fonte": "Meu arquivo", "arquivo": (b"a;b\n1;2", "x.csv")}
    app.run()
    assert not app.exception and app.error


def test_demais_paginas():
    app = abrir("resultados")
    abrir("exemplos")
    abrir("como_funciona")
    app = abrir("documentacao")
    for secao in app.radio[0].options:
        app.radio[0].set_value(secao).run()
        assert not app.exception, secao
