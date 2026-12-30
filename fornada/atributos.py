"""Entradas do modelo. Para prever o dia t, só se usa a venda até t-1 e o calendário, que já é conhecido.

Todas as vendas são divididas pela escala recente do item. Assim, o mesmo modelo serve para um item que vende
10 unidades por dia e para outro que vende 800, e também para uma loja que ele nunca viu.
"""
from __future__ import annotations

import warnings
from dataclasses import dataclass

import numpy as np
import pandas as pd

SEMANAS = 8


@dataclass
class Painel:
    """Vendas em matriz (série x dia). NaN marca dia fechado ou dia sem medida confiável."""
    M: np.ndarray            # venda por série e dia
    loja: np.ndarray         # índice da loja de cada série
    dias: pd.DatetimeIndex   # calendário; pode ir além do último dia com venda
    aberto: np.ndarray       # loja x dia
    feriado: np.ndarray      # dia
    ferias: np.ndarray       # dia
    series: pd.DataFrame     # loja e item de cada linha


def painel(d: pd.DataFrame, extra: int = 0) -> Painel:
    """d: loja, item, data, qtd, aberto, feriado, ferias. Uma linha por dia do calendário."""
    P = d.pivot(index=["loja", "item"], columns="data", values="qtd")
    dias = pd.DatetimeIndex(P.columns)
    A = d.groupby(["loja", "data"]).aberto.max().unstack().to_numpy(bool)
    lojas = list(d.groupby("loja").size().index)
    loja = np.array([lojas.index(l) for l in P.index.get_level_values(0)])
    M = P.to_numpy(float)
    M[~A[loja]] = np.nan
    c = d.groupby("data")[["feriado", "ferias"]].max()
    return Painel(M, loja, dias, A, c.feriado.to_numpy(float), c.ferias.to_numpy(float), P.index.to_frame(index=False))


def _media(x: np.ndarray, eixo: int = 1) -> np.ndarray:
    return np.nanmean(x, axis=eixo)


def _nivel(N: np.ndarray, t: int, dow: np.ndarray, idx: np.ndarray, k: int) -> np.ndarray:
    """Venda dos últimos k dias em relação ao que é usual em cada dia da semana (1 = usual)."""
    esperado = np.take_along_axis(idx, np.broadcast_to(dow[t - k:t], (N.shape[0], k)), 1)
    x = N[:, t - k:t]
    ok = ~np.isnan(x) & ~np.isnan(esperado)
    a, b = np.where(ok, x, 0).sum(1), np.where(ok, esperado, 0).sum(1)
    return np.where(b > 0, a / np.maximum(b, 1e-9), np.nan)


def _bloco(M: np.ndarray, N: np.ndarray, t: int, dow: np.ndarray, pre: str, completo: bool) -> tuple[dict, np.ndarray]:
    """Resumo da história de um conjunto de séries (itens ou lojas) até t-1."""
    f = {}
    esc = _media(N[:, t - 28:t])
    esc = np.where(np.isnan(esc), _media(N[:, max(0, t - 56):t]), esc)
    esc = np.maximum(esc, 0.5)
    W = np.stack([N[:, t - 7 * k] for k in range(1, SEMANAS + 1)], 1)
    j0 = t - 7 * SEMANAS
    idx = np.full((N.shape[0], 7), np.nan)
    for w in range(7):
        idx[:, w] = _media(N[:, j0:t][:, dow[j0:t] == w])
    f["sem_m4"], f["sem_m8"], f["sem_med"] = _media(W[:, :4]) / esc, _media(W) / esc, np.nanmedian(W, 1) / esc
    peso = 0.75 ** np.arange(SEMANAS) * ~np.isnan(W)
    f["sem_exp"] = np.where(peso.sum(1) > 0, np.nansum(W * peso, 1) / np.maximum(peso.sum(1), 1e-9), np.nan) / esc
    for k in (2, 3, 7, 14):
        f[f"nivel{k}"] = _nivel(N, t, dow, idx, k)
    f["regra"] = np.where(np.isnan(f["sem_m4"]), 1, f["sem_m4"]) * np.clip(np.nan_to_num(f["nivel7"], nan=1), 0.5, 2)
    f["media7"], f["media56"] = _media(N[:, t - 7:t]) / esc, _media(N[:, t - 56:t]) / esc
    a = t - 91
    f["media91"] = _media(N[:, a:t]) / esc if a >= 0 else np.full(len(esc), np.nan)
    # mesmo período do ano anterior: para onde foi o nível de vendas nas semanas seguintes
    b = t - 364
    if b >= 35:
        antes = np.maximum(_media(N[:, b - 28:b]), 0.5)
        f["ano_frente"], f["ano_semana"], f["ano_dia"] = _media(N[:, b:b + 14]) / antes, _media(N[:, b - 3:b + 4]) / antes, M[:, b] / antes
        f["ano_nivel"] = esc / antes
    else:
        f |= {k: np.full(len(esc), np.nan) for k in ("ano_frente", "ano_semana", "ano_dia", "ano_nivel")}
    for k in range(1, 8):
        f[f"dia_{k}"] = M[:, t - k] / esc
    if completo:
        for k in range(1, SEMANAS + 1):
            f[f"sem_{k}"] = W[:, k - 1] / esc
        f["sem_dp"] = np.nanstd(W, 1) / esc
        f["dp28"] = np.nanstd(N[:, t - 28:t], 1) / esc
        f["zeros"] = _media(np.where(np.isnan(N[:, t - 28:t]), np.nan, N[:, t - 28:t] == 0))
        f["sabado"], f["domingo"] = idx[:, 5] / esc, idx[:, 6] / esc
    return {pre + k: v for k, v in f.items()}, esc


def efeito_feriado(M: np.ndarray, N: np.ndarray, fer: np.ndarray, t: int) -> np.ndarray:
    """Média, nos feriados anteriores em que abriu, da venda dividida pela média das 4 semanas antes do feriado."""
    r = []
    for h in np.flatnonzero(fer[:t]):
        if h >= 28:
            r.append(M[:, h] / np.maximum(_media(N[:, h - 28:h]), 0.5))
    return _media(np.stack(r[-10:], 1)) if r else np.full(M.shape[0], np.nan)


def entradas(p: Painel, t: int, so_ativos: tuple[float, float, int] | None = None) -> pd.DataFrame:
    """Entradas para prever o dia de índice t, uma linha por série de loja aberta."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        dow = p.dias.dayofweek.to_numpy()
        M = p.M[:, :t]
        N = np.where(p.feriado[:t] > 0, np.nan, M)
        S = np.stack([np.where(np.isnan(M[p.loja == l]).all(0), np.nan, np.nansum(M[p.loja == l], 0)) for l in range(p.aberto.shape[0])])
        SN = np.where(p.feriado[:t] > 0, np.nan, S)
        f, esc = _bloco(M, N, t, dow, "", True)
        g, esc_l = _bloco(S, SN, t, dow, "loja_", False)
        f |= {k: v[p.loja] for k, v in g.items()}
        f["ef_feriado"], f["loja_ef_feriado"] = efeito_feriado(M, N, p.feriado, t), efeito_feriado(S, SN, p.feriado, t)[p.loja]
    n = len(esc)
    f["log_esc"], f["log_loja"], f["parte"] = np.log(esc), np.log(esc_l)[p.loja], esc / esc_l[p.loja]
    f["dow"] = np.full(n, dow[t])
    ang = 2 * np.pi * p.dias[t].dayofyear / 365.25
    f["ano_sen"], f["ano_cos"], f["dia_mes"] = np.full(n, np.sin(ang)), np.full(n, np.cos(ang)), np.full(n, p.dias[t].day)
    z = lambda v, i: float(v[i]) if 0 <= i < len(v) else 0.0
    for nome, k in (("fer", 0), ("fer_am", 1), ("fer_2", 2), ("fer_ont", -1)):
        f[nome] = np.full(n, z(p.feriado, t + k))
    f["ferias"], f["ferias_ant"] = np.full(n, z(p.ferias, t)), np.full(n, z(p.ferias, t - 7))
    ab = lambda i: (p.aberto[:, i] if 0 <= i < p.aberto.shape[1] else np.ones(p.aberto.shape[0], bool))[p.loja].astype(float)
    f["aberto_ont"], f["aberto_am"] = ab(t - 1), ab(t + 1)
    x = pd.DataFrame(f).astype("float32")
    x.insert(0, "serie", np.arange(n))
    x.insert(1, "t", t)
    x["escala"] = esc
    ok = p.aberto[p.loja, t].copy()
    if so_ativos:
        med, pres, obs = so_ativos
        u = p.M[:, t - 28:t]
        q = (~np.isnan(u)).sum(1)
        ok &= (q >= obs) & (np.nan_to_num(u).sum(1) >= med * q) & ((np.nan_to_num(u) > 0).sum(1) >= pres * q)
    return x[ok]


FORA_DO_MODELO = ("serie", "t", "escala", "y", "base", "data", "loja_id", "item", "chuva", "temp", "promo")
def colunas(x: pd.DataFrame) -> list[str]:
    return [c for c in x.columns if c not in FORA_DO_MODELO]
