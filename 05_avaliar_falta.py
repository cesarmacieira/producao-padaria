"""ETAPA 5 - Mede a correção dos dias em que o item acabou, e quanto o modelo perde com pouco histórico ou mais antecedência.

a) frescos: dias completos de lojas reais, cortados na hora em que itens de fato acabaram em outros dias;
b) padaria francesa: produção simulada pela regra da média, que esgota itens, e previsão feita sem e com a correção;
c) as três bases: previsão com histórico curto e com mais dias de antecedência.
"""
import json
import warnings

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

from config import BRUTOS, MEDIA_MIN, MODELOS, OBS_MIN, PERIODOS, PRESENCA_MIN, PROC, RELATORIOS
from fornada import decisao as D
from fornada.atributos import entradas, painel
from fornada.modelo import Modelo
from fornada.ruptura import PESO, completar, corrigir

warnings.simplefilter("ignore", RuntimeWarning)


def frescos() -> dict:
    t = pq.read_table(BRUTOS / "fresh" / "train.parquet", columns=["hours_sale", "hours_stock_status"])
    s, r = [np.concatenate([c.flatten().to_numpy() for c in t[k].chunks]).reshape(-1, 90, 24) for k in ("hours_sale", "hours_stock_status")]
    r = r[:, :, 6:22]
    C = np.concatenate([s[:, :, :7].sum(2, keepdims=True), s[:, :, 7:22]], 2).astype("float32").cumsum(2)
    cheio, tot = r.sum(2) == 0, C[:, :, -1]
    ini = 16 - np.argmax(r[:, :, ::-1] == 0, 2)
    dist = ini[(r[:, :, -1] == 1) & (ini == 16 - r.sum(2)) & (ini > 2) & (ini < 16)]
    rng, saida = np.random.default_rng(0), dict(series=len(s), dias_com_falta=float((r.sum(2) > 0).mean()), peso=PESO)
    for nome, (a, b) in {"validacao": (28, 59), "teste": (59, 90)}.items():
        L = []
        for d in range(a, b):
            w = cheio[:, d - 28:d]
            n = w.sum(1)
            u = (C[:, d - 28:d] * w[:, :, None]).sum(1) / np.maximum(n, 1)[:, None]
            i = np.flatnonzero(cheio[:, d] & (n >= 10) & (tot[:, d] > 0))
            i = rng.choice(i, min(len(i), 4000), False)
            h = rng.choice(dist, len(i)) - 1
            L.append(np.stack([tot[i, d], C[i, d, h], u[i, h], u[i, -1] - u[i, h], (h + 1) / 16], 1))
        y, v, ate, resto, parte = np.concatenate(L).T
        z = ate + resto
        f = {"sem_correcao": v, "com_correcao": completar(v, ate, resto), "sem_venda_por_hora": completar(v, z * parte, z * (1 - parte))}
        saida[nome] = dict(n=len(y), **{k: dict(erro=float(100 * np.abs(y - p).sum() / y.sum()), vies=float(100 * (p.sum() / y.sum() - 1))) for k, p in f.items()})
    return saida


def francesa() -> dict:
    v, d = pd.read_parquet(PROC / "francesa_horas.parquet"), pd.read_parquet(PROC / "vendas.parquet")
    p = painel(d[d.base == "francesa"])
    v, dias, ab = v[v.qtd > 0], p.dias, p.aberto[0]
    H = np.zeros((len(p.M), len(dias), 24))
    np.add.at(H, (v.item.map({k: i for i, k in enumerate(p.series.item)}).to_numpy(), (v.data - dias[0]).dt.days.to_numpy(), v.hora.astype(int).to_numpy()), v.qtd.to_numpy())
    real = H.sum(2)
    M = np.where(ab, real, np.nan)
    prod = np.full(real.shape, np.inf)
    for t in range(28, len(dias)):
        prod[:, t] = np.ceil(np.nan_to_num(np.nanmean(np.stack([M[:, t - 7 * k] for k in (1, 2, 3, 4)]), 0), nan=1e9) * 1.1).clip(1)
    C = np.minimum(H.cumsum(2), prod[:, :, None])
    Hc, hora = np.diff(C, axis=2, prepend=0), np.where(real > prod, np.argmax(C >= prod[:, :, None], 2), np.nan)
    casos = {"venda_completa": real, "sem_correcao": Hc.sum(2), "com_correcao": corrigir(Hc, ab, dias.dayofweek.to_numpy(), hora)[0]}
    m = Modelo(MODELOS / "teste_sem5")
    ts = [t for t in np.flatnonzero(ab) if pd.Timestamp(PERIODOS["francesa"][1]) <= dias[t] <= pd.Timestamp(PERIODOS["francesa"][2])]
    p.M = M
    ref = [entradas(p, t, (MEDIA_MIN, PRESENCA_MIN, OBS_MIN)).serie.to_numpy() for t in ts]
    r = dict(perdida=float(100 * (1 - Hc.sum() / real.sum())))
    for nome, a in casos.items():
        p.M = np.where(ab, a, np.nan)
        x = pd.concat([entradas(p, t).set_index("serie", drop=False).loc[s] for t, s in zip(ts, ref)])
        y, q = real[x.serie, x.t], m.prever(x)
        P = D.produzir(q, m.quantis, 0.8)
        r[nome] = dict(erro=float(100 * np.abs(q[:, 5] - y).sum() / y.sum()), vies=float(100 * (q[:, 5].sum() / y.sum() - 1)), sobra=float(100 * np.maximum(P - y, 0).sum() / y.sum()), falta=float(100 * np.maximum(y - P, 0).sum() / y.sum()))
    return r


def historico() -> dict:
    """Erro em lojas nunca vistas, com o histórico cortado e com mais antecedência."""
    d, r = pd.read_parquet(PROC / "vendas.parquet"), {}
    alvo = pd.read_parquet(PROC / "previsao_teste.parquet", columns=["base", "loja_id", "item", "data"])
    g = __import__("importlib").import_module("03_treinar").grupos(alvo)
    for base in PERIODOS:
        p = painel(d[d.base == base])
        M = p.M.copy()
        al = alvo[alvo.base == base].assign(g=g[alvo.base == base])
        pos = {(l, i): k for k, (l, i) in enumerate(p.series.itertuples(index=False, name=None))}
        al["serie"], al["t"] = [pos[k] for k in zip(al.loja_id, al.item)], (al.data - p.dias[0]).dt.days
        datas = sorted(al.t.unique())[::3 if base == "rede" else 1]
        modelos = {k: Modelo(MODELOS / f"teste_sem{k}") for k in al.g.unique()}
        for nome, (hist, ant) in {"completo": (10**6, 1), "um_ano": (365, 1), "seis_meses": (182, 1), "oito_semanas": (56, 1), "cinco_semanas": (35, 1), "antes_2": (10**6, 2), "antes_3": (10**6, 3), "antes_7": (10**6, 7)}.items():
            Y, Q = [], []
            for t in datas:
                p.M = M.copy()
                p.M[:, :max(0, t - hist)] = np.nan
                p.M[:, t - ant + 1:t] = np.nan
                z = al[al.t == t]
                x = entradas(p, t).set_index("serie", drop=False).reindex(z.serie.to_numpy())
                for k in z.g.unique():
                    s = (z.g == k).to_numpy() & x.escala.notna().to_numpy()
                    if s.any():
                        Q.append(modelos[k].prever(x[s])[:, 5])
                        Y.append(M[z.serie.to_numpy()[s], t])
            y, q = np.concatenate(Y), np.concatenate(Q)
            r.setdefault(base, {})[nome] = float(100 * np.abs(y - q).sum() / y.sum())
        print(base, {k: round(v, 1) for k, v in r[base].items()}, flush=True)
    return r


if __name__ == "__main__":
    s = {"frescos": frescos(), "francesa": francesa(), "historico": historico()}
    print(json.dumps({k: s[k] for k in ("frescos", "francesa")}, indent=1))
    (RELATORIOS / "falta.json").write_text(json.dumps(s, indent=1), encoding="utf-8")
