"""ETAPA 4 - Mede o erro e a decisão no período de teste, em lojas que o modelo nunca viu e em lojas do treino."""
import json
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

from config import MODELOS, PERIODOS, PROC, RELATORIOS
from fornada import decisao as D, regras as R
from fornada.adaptacao import ajustar
from fornada.modelo import Modelo

NIVEIS = np.linspace(0.3, 0.97, 45)
ALVOS = (3, 5, 8, 12)


def erro(y, p):
    return 100 * np.abs(y - p).sum() / y.sum()


def curva(y, f, ks):
    a = np.array([[100 * np.maximum(f(k) - y, 0).sum() / y.sum(), 100 * np.maximum(y - f(k), 0).sum() / y.sum()] for k in ks])
    return a[np.argsort(a[:, 1])]


def sobra_em(c, falta):
    return float(np.interp(falta, c[:, 1], c[:, 0]))


def grupos(x):
    import importlib
    return importlib.import_module("03_treinar").grupos(x)


def curvas(x, q, qs):
    y, sd = x.y.to_numpy(), R.desvio(x)
    c = {"modelo": curva(y, lambda k: D.produzir(q, qs, k), NIVEIS)}
    for n, r in R.previsao(x).items():
        c[n + " x fator"] = curva(y, lambda k: np.ceil(r * k), np.linspace(0.8, 2.4, 60))
        c[n + " + reserva"] = curva(y, lambda k: np.ceil(r + k * sd), np.linspace(-0.6, 4, 60))
    return c


def adaptar_loja(arg) -> tuple[np.ndarray, np.ndarray, list[float]]:
    """Refaz o ajuste à loja no começo de cada mês do teste, só com os dias já passados. Devolve posições e quantis."""
    z, q, ini, cols, meio = arg
    pos, saida, pesos = [], [], []
    for c in pd.date_range(ini, z.data.max(), freq="MS"):
        a, b = (z.data < c).to_numpy(), ((z.data >= c) & (z.data < c + pd.offsets.MonthBegin(1))).to_numpy()
        if b.any():
            aj = ajustar(z[a], q[a, meio], cols)
            pesos.append(aj.peso)
            pos.append(z.pos.to_numpy()[b])
            saida.append(aj.aplicar(z[b], q[b], cols, meio))
    return np.concatenate(pos), np.concatenate(saida), pesos


def main() -> None:
    x = pd.read_parquet(PROC / "tabela.parquet")
    f = lambda i: x.base.map(lambda b: PERIODOS[b][i]).astype("datetime64[ns]")
    g = grupos(x)
    s = ((x.data >= f(1)) & (x.data <= f(2))).to_numpy()
    tudo = x.assign(g=g, pos=np.cumsum(s) - 1)[(x.data <= f(2)).to_numpy()].sort_values("data", kind="stable")
    x, g = x[s].reset_index(drop=True), g[s].reset_index(drop=True)
    m = Modelo(MODELOS / "teste")
    qs, visto = m.quantis, m.prever(x)
    j50 = list(qs.round(3)).index(0.5)
    geral, novo, tarefas = np.zeros_like(visto), np.zeros_like(visto), []
    for k in range(7):
        t = tudo[tudo.g == k]
        q = Modelo(MODELOS / f"teste_sem{k}").prever(t)
        teste = (t.data >= PERIODOS[t.base.iloc[0]][1]).to_numpy()
        geral[t.pos.to_numpy()[teste]] = q[teste]
        for _, i in t.groupby("loja_id").indices.items():
            tarefas.append((t.iloc[i], q[i], PERIODOS[t.base.iloc[0]][1], m.cols, j50))
    pesos = {}
    with ProcessPoolExecutor(6) as ex:
        for (z, *_), (pos, q, w) in zip(tarefas, ex.map(adaptar_loja, tarefas)):
            novo[pos] = q
            pesos.setdefault(z.base.iloc[0], []).extend(w)
    regras, rng, r = R.previsao(x), np.random.default_rng(0), {}
    for b in PERIODOS:
        i = (x.base == b).to_numpy()
        z, y = x[i].reset_index(drop=True), x.y.to_numpy()[i]
        loja = lambda p: erro(*z.assign(p=p).groupby(["loja_id", "data"])[["y", "p"]].sum().to_numpy().T)
        e = {"modelo_loja_nova": novo[i][:, j50], "modelo_geral": geral[i][:, j50], "modelo_loja_no_treino": visto[i][:, j50], **{n: v[i] for n, v in regras.items()}}
        melhor = min(regras, key=lambda n: erro(y, regras[n][i]))
        # intervalos por sorteio de semanas inteiras
        sem = (z.data - z.data.min()).dt.days // 7
        ids = [np.flatnonzero(sem == w) for w in sem.unique()]
        bs = [np.concatenate([ids[k] for k in rng.integers(0, len(ids), len(ids))]) for _ in range(300)]
        ic = lambda v: [round(float(a), 2) for a in np.percentile(v, [2.5, 97.5])]
        c = curvas(z, novo[i], qs)
        dec = {}
        for a in ALVOS:
            t = {n: sobra_em(v, a) for n, v in c.items()}
            regra = min((n for n in t if n != "modelo"), key=t.get)
            dec[a] = dict(modelo=t["modelo"], melhor_regra=regra, regra=t[regra], corte=100 * (1 - t["modelo"] / t[regra]), todas=t)
        # intervalo do corte de sobra com 5% de falta, sempre contra a mesma regra
        regra5, cortes = dec[5]["melhor_regra"], []
        base5, tipo = regra5.split(" ", 1)
        P = np.stack([D.produzir(novo[i], qs, k) for k in NIVEIS], 1)
        K = np.stack([np.ceil(regras[base5][i] * k) if "fator" in tipo else np.ceil(regras[base5][i] + k * R.desvio(z)) for k in (np.linspace(0.8, 2.4, 60) if "fator" in tipo else np.linspace(-0.6, 4, 60))], 1)
        for w in bs[:200]:
            t = []
            for M in (P, K):
                d = M[w] - y[w][:, None]
                a = np.stack([np.maximum(d, 0).sum(0), np.maximum(-d, 0).sum(0)], 1) / y[w].sum() * 100
                t.append(sobra_em(a[np.argsort(a[:, 1])], 5))
            cortes.append(100 * (1 - t[0] / t[1]))
        dec[5]["corte_ic"] = ic(cortes)
        n80 = D.produzir(novo[i], qs, 0.8)
        esp = D.esperado(novo[i], qs, n80)
        pq = lambda s: {str(k): dict(n=int(len(v)), media=round(float(y[v].mean()), 1), modelo=round(erro(y[v], novo[i][v, j50]), 1), regra=round(erro(y[v], regras[melhor][i][v]), 1)) for k, v in z.groupby(s).indices.items()}
        r[b] = dict(n=int(len(z)), itens=int(z.item.nunique()), lojas=int(z.loja_id.nunique()), dias=int(z.data.nunique()), inicio=str(z.data.min().date()), fim=str(z.data.max().date()), media=float(y.mean()),
                    erro={n: erro(y, p) for n, p in e.items()}, erro_ic={n: ic([erro(y[w], p[w]) for w in bs]) for n, p in e.items()}, erro_loja={n: loja(p) for n, p in e.items()}, melhor_regra=melhor,
                    pesos_ajuste={str(w): pesos[b].count(w) for w in sorted(set(pesos[b]))},
                    vies=100 * (novo[i][:, j50].sum() / y.sum() - 1), cobertura={str(q): float((y <= novo[i][:, k]).mean()) for k, q in enumerate(qs.round(3))}, decisao=dec,
                    nivel80=dict(sobra=100 * np.maximum(n80 - y, 0).sum() / y.sum(), falta=100 * np.maximum(y - n80, 0).sum() / y.sum(), sobra_prevista=100 * esp["sobra"].sum() / y.sum(), falta_prevista=100 * esp["falta"].sum() / y.sum(), bastou=float((y <= n80).mean())),
                    por_mes=pq(z.data.dt.strftime("%Y-%m")), por_dia=pq(z.data.dt.dayofweek), por_feriado=pq(z.fer.astype(int)), por_item=pq("item"), por_volume=pq(pd.cut(z.escala, [0, 10, 20, 50, 100, 1e9], labels=["até 10", "10 a 20", "20 a 50", "50 a 100", "mais de 100"]).astype(str)),
                    por_loja=pq("loja_id") if b == "rede" else {}, curva={n: v[:: 3].round(2).tolist() for n, v in c.items() if n in ("modelo", dec[5]["melhor_regra"])})
        print(b, r[b]["n"], {k: round(v, 1) for k, v in r[b]["erro"].items()}, "| loja", {k: round(v, 1) for k, v in r[b]["erro_loja"].items()})
        print("   ", {a: (round(v["modelo"], 1), round(v["regra"], 1), v["melhor_regra"], round(v["corte"])) for a, v in dec.items()}, dec[5]["corte_ic"], {k: round(v, 2) for k, v in r[b]["nivel80"].items()})
    (RELATORIOS / "avaliacao.json").write_text(json.dumps(r, indent=1, ensure_ascii=False), encoding="utf-8")
    pd.concat([x[["base", "loja_id", "item", "data", "y"]], pd.DataFrame(novo, columns=[f"q{q:g}" for q in qs])], axis=1).to_parquet(PROC / "previsao_teste.parquet", index=False)


if __name__ == "__main__":
    main()
