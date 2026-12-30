"""Do painel da loja para a ficha de produção, e a conferência do modelo nos últimos dias da própria loja."""
from __future__ import annotations

import numpy as np
import pandas as pd

from fornada import decisao as D, regras as R
from fornada.adaptacao import Ajuste, ajustar
from fornada.atributos import Painel, entradas

FOLGA = 120     # dias vazios antes do início, para o histórico curto não estourar as janelas


def painel(b: dict, feriado_local: int | None = None) -> Painel:
    k, n, D_ = len(b["itens"]), b["n"], len(b["dias"])
    M = np.full((k, FOLGA + D_), np.nan)
    M[:, FOLGA:FOLGA + n] = np.where(b["aberto"], b["venda"], np.nan)
    ab = np.zeros((1, FOLGA + D_), bool)
    ab[0, FOLGA:FOLGA + n] = b["aberto"]
    ab[0, FOLGA + n:] = [abre_em(b, i) for i in range(n, D_)]
    fer = np.concatenate([np.zeros(FOLGA), b["feriado"]])
    if feriado_local is not None:
        fer[FOLGA + feriado_local] = 1
    dias = pd.date_range(b["dias"][0] - pd.Timedelta(days=FOLGA), periods=FOLGA + D_)
    return Painel(M, np.zeros(k, int), dias, ab, fer, np.zeros(FOLGA + D_), pd.DataFrame(dict(loja="", item=b["itens"])))


def abre_em(b: dict, i: int) -> bool:
    """A loja costuma abrir nesse dia da semana? Olha as últimas quatro ocorrências."""
    u = [j for j in range(b["n"] - 1, -1, -1) if b["dow"][j] == b["dow"][i] and not b["feriado"][j]][:4]
    return bool(u) and np.mean(b["aberto"][u]) >= 0.5


def proximo_dia(b: dict) -> int:
    return next((i for i in range(b["n"], len(b["dias"])) if abre_em(b, i)), b["n"])


def ativos(b: dict, min_media: float = 0.5) -> np.ndarray:
    """Itens que ainda vendem: aparecem em pelo menos 30% dos dias abertos das últimas quatro semanas."""
    a = max(0, b["n"] - 28)
    v = b["venda"][:, a:b["n"]][:, b["aberto"][a:]]
    return (v.mean(1) >= min_media) & ((v > 0).mean(1) >= 0.3)


def prever(modelo, b: dict, dia: int, feriado_local: bool = False, ajuste: Ajuste | None = None) -> tuple[pd.DataFrame, np.ndarray]:
    """Entradas e quantis da venda do dia, só para os itens ativos."""
    p = painel(b, dia if feriado_local else None)
    p.aberto[0, FOLGA + dia] = True
    x = entradas(p, FOLGA + dia)
    x = x[ativos(b)[x.serie]].reset_index(drop=True)
    q = modelo.prever(x)
    return x, (ajuste.aplicar(x, q, modelo.cols, meio(modelo.quantis)) if ajuste else q)


def ficha(b: dict, x: pd.DataFrame, q: np.ndarray, quantis: np.ndarray, nivel, lote) -> pd.DataFrame:
    prod = D.produzir(q, quantis, nivel, lote)
    e = D.esperado(q, quantis, prod)
    k = lambda v: q[:, int(np.argmin(np.abs(quantis - v)))]
    return pd.DataFrame({"item": np.array(b["itens"])[x.serie], "produzir": prod.astype(int), "procura": e["procura"], "de": k(0.1), "ate": k(0.9), "sobra": e["sobra"], "falta": e["falta"], "acaba": e["acaba"],
                         "usual": R.previsao(x)["media4"], "preco": b["preco"][x.serie], "custo": b["custo"][x.serie], "serie": x.serie})


def meio(quantis: np.ndarray) -> int:
    return int(np.argmin(np.abs(np.asarray(quantis) - 0.5)))


def aprender(modelo, b: dict, dias: int = 42) -> tuple[Ajuste, pd.DataFrame, np.ndarray]:
    """Ajusta o modelo à loja e refaz a previsão dos últimos dias, sempre só com o que se sabia na véspera.

    Devolve o ajuste para o próximo dia, as linhas dos últimos dias e os quantis previstos para elas. Nesta conferência,
    o ajuste usado é outro: aprende só com os dias anteriores ao primeiro dia conferido.
    """
    p = painel(b)
    r = []
    for i in range(max(14, b["n"] - 730), b["n"]):
        if b["aberto"][i]:
            x = entradas(p, FOLGA + i, (3.0, 0.5, 10))
            if len(x):
                x["y"] = p.M[x.serie, FOLGA + i]
                r.append(x)
    if not r:
        return Ajuste(), pd.DataFrame(), np.zeros((0, len(modelo.quantis)))
    x = pd.concat(r, ignore_index=True)
    q, k = modelo.prever(x), meio(modelo.quantis)
    fim = (x.t >= FOLGA + max(35, b["n"] - dias)).to_numpy()
    antes = ajustar(x[~fim], q[~fim, k], modelo.cols) if (~fim).any() else Ajuste()
    z = x[fim].reset_index(drop=True)
    return ajustar(x, q[:, k], modelo.cols), z, antes.aplicar(z, q[fim], modelo.cols, k)


def comparar(x: pd.DataFrame, q: np.ndarray, quantis: np.ndarray, nivel: float) -> dict:
    """Sobra e falta do modelo e da média das quatro semanas, com a margem da regra acertada para dar a mesma falta."""
    y = x.y.to_numpy()
    prod = D.produzir(q, quantis, nivel)
    s = lambda p: (100 * np.maximum(p - y, 0).sum() / y.sum(), 100 * np.maximum(y - p, 0).sum() / y.sum())
    r = R.previsao(x)["media4"]
    c = np.array([s(np.ceil(r * k)) for k in np.linspace(0.6, 3, 120)])
    c = c[np.argsort(c[:, 1])]
    a = s(prod)
    med = q[:, meio(quantis)]
    return dict(sobra=a[0], falta=a[1], sobra_regra=float(np.interp(a[1], c[:, 1], c[:, 0])), erro=100 * np.abs(y - med).sum() / y.sum(), erro_regra=100 * np.abs(y - r).sum() / y.sum(), linhas=len(y))
