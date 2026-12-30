"""ETAPA 6 - Gera os arquivos de exemplo que o visitante baixa e envia no aplicativo."""
import numpy as np
import pandas as pd

from config import APP, LOJA_EXEMPLO, PROC
from fornada.calendario import feriados

# item, média por dia, preço, custo, peso de sábado, peso de domingo, onda do ano (positiva = inverno)
ITENS = [("Pão francês", 620, 0.90, 0.32, 1.18, 1.05, 0.04), ("Pão de queijo", 145, 4.50, 1.60, 1.25, 1.30, 0.02), ("Pão integral", 24, 14.90, 5.80, 1.10, 0.80, 0.00), ("Pão doce", 46, 5.50, 1.90, 1.15, 1.10, 0.05),
         ("Croissant", 32, 9.90, 3.90, 1.45, 1.55, 0.03), ("Bolo de cenoura (fatia)", 27, 8.90, 2.80, 1.20, 1.25, 0.06), ("Sonho", 30, 7.50, 2.40, 1.35, 1.45, 0.04), ("Coxinha", 68, 7.90, 2.70, 1.15, 0.90, 0.00),
         ("Empada de frango", 34, 8.90, 3.20, 1.10, 0.95, 0.03), ("Frango assado", 26, 44.90, 23.00, 1.90, 2.90, 0.00), ("Costela assada (porção)", 11, 59.90, 33.00, 1.80, 2.60, 0.02), ("Lasanha (porção)", 18, 27.90, 11.50, 1.40, 2.00, 0.08),
         ("Maionese (porção)", 13, 16.90, 6.20, 1.80, 2.70, -0.04), ("Farofa (porção)", 12, 12.90, 3.60, 1.70, 2.40, 0.00)]
INICIO, FIM = "2025-10-01", "2026-11-27"
HORAS = np.arange(7, 20)
CURVAS = {"pao": [10, 14, 11, 7, 5, 5, 4, 4, 6, 11, 13, 8, 2], "tarde": [3, 5, 7, 8, 8, 8, 7, 9, 12, 13, 11, 7, 2], "almoco": [0, 0, 1, 5, 20, 30, 22, 8, 3, 2, 4, 4, 1]}


def simular() -> pd.DataFrame:
    rng = np.random.default_rng(7)
    dias = pd.date_range(INICIO, FIM)
    fer = feriados("Brasil", (2025, 2026))
    natal = {pd.Timestamp("2025-12-25"), pd.Timestamp("2026-01-01")}
    # movimento da loja, com a variação medida nas 35 lojas reais antes de 2018: nível que muda cerca de 1,7% por semana
    # e desvio diário de 16%, com autocorrelação perto de 0,1 por vários dias
    lento = np.exp(np.cumsum(rng.normal(0, 0.017 / np.sqrt(7), len(dias))))
    lento /= lento.mean()
    ar = np.zeros(len(dias))
    for d in range(1, len(dias)):
        ar[d] = 0.75 * ar[d - 1] + rng.normal(0, 0.16 * np.sqrt(0.15 * (1 - 0.75**2)))
    loja = lento * np.exp(ar + rng.normal(0, 0.16 * np.sqrt(0.85), len(dias)))
    linhas, hist = [], {}
    for k, (item, media, preco, custo, sab, dom, onda) in enumerate(ITENS):
        curva = np.array(CURVAS["almoco" if k >= 9 else "pao" if k in (0, 2) else "tarde"], float)
        curva /= curva.sum()
        for d, dia in enumerate(dias):
            if dia in natal:
                continue
            w = {5: sab, 6: dom, 4: 1.06, 0: 0.93}.get(dia.dayofweek, 1.0) * (0.85 if dia.date() in fer and dia.dayofweek < 5 else 1)
            mes = 1.06 if dia.day <= 8 else 1.0
            lam = media * w * mes * loja[d] * (1 + onda * np.cos(2 * np.pi * (dia.dayofyear - 196) / 365)) * rng.gamma(60, 1 / 60)
            v = rng.poisson(lam * curva)
            # a loja produz a média das quatro semanas com 12% de margem; quando acaba, a venda para
            ant = [hist[(k, d - 7 * s)] for s in (1, 2, 3, 4) if (k, d - 7 * s) in hist]
            prod = np.ceil(np.mean(ant) * 1.12) if len(ant) == 4 else 10**6
            c = np.minimum(v.cumsum(), prod)
            acabou = v.sum() > prod
            hist[(k, d)] = c[-1] * (1.05 if acabou else 1)
            hora = int(HORAS[np.argmax(c >= prod)]) if acabou else None
            for h, q in zip(HORAS, np.diff(c, prepend=0)):
                if q > 0:
                    linhas.append((dia, int(h), item, int(q), preco, custo, hora))
    return pd.DataFrame(linhas, columns=["data", "hora", "item", "quantidade", "preco", "custo", "acabou_as"])


def main() -> None:
    APP.mkdir(exist_ok=True)
    h = simular()
    h["acabou_as"] = h.acabou_as.astype("Int64")
    dia = h.groupby(["data", "item"], sort=False).agg(quantidade=("quantidade", "sum"), preco=("preco", "first"), custo=("custo", "first"), acabou_as=("acabou_as", "first")).reset_index().sort_values(["data"], kind="stable")
    formato = dict(index=False, sep=";", decimal=",", date_format="%d/%m/%Y", encoding="utf-8-sig")
    dia.to_csv(APP / "exemplo_padaria_rotisseria.csv", **formato)
    with pd.ExcelWriter(APP / "exemplo_padaria_rotisseria.xlsx", datetime_format="DD/MM/YYYY") as w:
        dia.to_excel(w, index=False, sheet_name="vendas")
    h[h.data >= "2026-06-01"].sort_values(["data", "hora"], kind="stable").to_csv(APP / "exemplo_venda_por_hora.csv", **formato)
    v = pd.read_parquet(PROC / "vendas.parquet")
    r = v[(v.base == "rede") & (v.loja == LOJA_EXEMPLO) & (v.data >= "2018-01-01") & (v.data <= "2019-04-12") & (v.aberto == 1)].copy()
    r["item"] = r.item.map({"101": "Produto 101", "109": "Produto 109", "110": "Produto 110"})
    r = r[["data", "item", "qtd"]].rename(columns=dict(qtd="quantidade")).sort_values(["data", "item"])
    r["quantidade"] = r.quantidade.round(1)
    r.to_csv(APP / "exemplo_loja_real_alemanha.csv", **formato)
    print(dia.groupby("item").agg(m=("quantidade", "mean"), falta=("acabou_as", lambda s: s.notna().mean())).round(2))
    for f in APP.iterdir():
        print(f.name, f.stat().st_size // 1024, "KB")


if __name__ == "__main__":
    main()
