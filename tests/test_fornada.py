"""Confere o que mais pode dar errado: uso de informação do futuro, conta da decisão e leitura de planilhas."""
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from fornada import decisao as D, previsao as P
from fornada.atributos import entradas
from fornada.calendario import pascoa
from fornada.leitura import Erro, ler, montar
from fornada.modelo import Modelo
from fornada.ruptura import completar, corrigir

RAIZ = Path(__file__).parents[1]
QS = np.array([0.05, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.85, 0.9, 0.95, 0.975])


def exemplo(nome="exemplo_padaria_rotisseria.csv"):
    d = ler((RAIZ / "dados_app" / nome).read_bytes(), nome)
    return montar(d, d.loja.iloc[0])


def test_entradas_nao_mudam_com_o_futuro():
    p = P.painel(exemplo())
    t = 400
    antes = entradas(p, t)
    p.M[:, t:] = 9999
    pd.testing.assert_frame_equal(antes, entradas(p, t))


def test_decisao():
    q = np.linspace(50, 150, len(QS))[None]
    prod = D.produzir(q, QS, 0.8)
    assert prod[0] == pytest.approx(q[0, 8], abs=2)
    assert D.produzir(q, QS, 0.8, 24)[0] % 24 == 0
    e = D.esperado(q, QS, prod)
    # quantidade menos procura média é igual a sobra menos falta
    assert e["sobra"][0] - e["falta"][0] == pytest.approx(prod[0] - e["procura"][0], abs=1e-6)
    assert D.nivel_economico(np.array([10.0]), np.array([4.0]))[0] == pytest.approx(0.6)


def test_correcao_da_falta():
    assert completar(np.array([50.0]), np.array([50.0]), np.array([30.0]))[0] == pytest.approx(80)
    H = np.zeros((1, 40, 24))
    H[0, :, 8:18] = 5
    H[0, 39, 12:] = 0
    hora = np.full((1, 40), np.nan)
    hora[0, 39] = 11
    proc, _ = corrigir(H, np.ones(40, bool), np.arange(40) % 7, hora)
    assert proc[0, 39] == pytest.approx(50) and proc[0, 38] == 50


def test_leitura_de_formatos():
    dias = pd.date_range("2026-01-01", periods=60)
    base = "\n".join(f"{x:%d/%m/%Y};Pão;1.{i:03d},5;R$ 2,50" for i, x in enumerate(dias))
    d = ler(("Data;Produto;Qtd;Preço\n" + base).encode("latin-1"), "a.csv")
    assert d.qtd.iloc[0] == 1000.5 and d.preco.iloc[0] == 2.5 and d.data.iloc[31] == pd.Timestamp("2026-02-01")
    d = ler(("date,article,quantity\n" + "\n".join(f"{x:%Y-%m-%d},A,3" for x in dias)).encode(), "b.csv")
    assert montar(d, "Loja única")["venda"].sum() == 180
    for ruim in (b"", b"x;y\n1;2", b"\x00\x01\x02", "data;item;quantidade\nontem;a;b".encode()):
        with pytest.raises(Erro):
            ler(ruim, "c.csv")
    with pytest.raises(Erro):
        montar(d[d.data < "2026-01-20"], "Loja única")


def test_excel_e_csv_iguais():
    a, b = exemplo(), exemplo("exemplo_padaria_rotisseria.xlsx")
    np.testing.assert_allclose(a["venda"], b["venda"])


def test_previsao_completa():
    m, b = Modelo(RAIZ / "modelos" / "app"), exemplo()
    x, q = P.prever(m, b, P.proximo_dia(b))
    f = P.ficha(b, x, q, m.quantis, 0.8, 1)
    assert len(f) == 14 and (np.diff(q, axis=1) >= 0).all() and (f.produzir > 0).all()
    assert f.acaba.between(0.1, 0.35).all()


def test_pascoa():
    assert [str(pascoa(a)) for a in (2019, 2022, 2026, 2027)] == ["2019-04-21", "2022-04-17", "2026-04-05", "2027-03-28"]
