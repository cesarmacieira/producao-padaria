"""ETAPA 3a - Monta a tabela de treino: uma linha por loja, item e dia, com o que era conhecido na véspera."""
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

from config import MEDIA_MIN, OBS_MIN, PRESENCA_MIN, PROC
from fornada.atributos import entradas, painel


def parte(arg):
    base, ini, fim = arg
    d = pd.read_parquet(PROC / "vendas.parquet")
    d = d[d.base == base]
    p = painel(d)
    r = []
    for t in range(ini, min(fim, len(p.dias))):
        x = entradas(p, t, (MEDIA_MIN, PRESENCA_MIN, OBS_MIN))
        x["y"] = p.M[x.serie, t]
        r.append(x)
    x = pd.concat(r)
    x["base"], x["data"] = base, p.dias[x.t]
    x["loja_id"], x["item"] = p.series.loja.to_numpy()[x.serie], p.series.item.to_numpy()[x.serie]
    e = d[["loja", "item", "data", "chuva", "temp", "promo"]].rename(columns={"loja": "loja_id"})
    return x.merge(e, on=["loja_id", "item", "data"], how="left")


if __name__ == "__main__":
    n = {b: len(x) for b, x in pd.read_parquet(PROC / "vendas.parquet", columns=["base", "data"]).drop_duplicates().groupby("base")}
    tarefas = [(b, i, i + 100) for b, k in n.items() for i in range(57, k, 100)]
    with ProcessPoolExecutor(8) as ex:
        x = pd.concat(ex.map(parte, tarefas), ignore_index=True)
    assert x.y.notna().all()
    x.to_parquet(PROC / "tabela.parquet", index=False)
    print(x.groupby("base").agg(n=("y", "size"), ini=("data", "min"), media=("y", "mean")))
