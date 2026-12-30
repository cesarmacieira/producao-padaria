"""ETAPA 2 - Deixa as bases no mesmo formato: uma linha por loja, item e dia do calendário."""
import json

import numpy as np
import pandas as pd

from config import BRUTOS, PROC, RELATORIOS
from fornada.calendario import feriados

COLS = ["base", "loja", "item", "data", "qtd", "aberto", "feriado", "ferias", "promo", "chuva", "temp"]
# Não são produção: fatiar o pão, bebidas, itens sem nome e lançamentos genéricos
FORA = {"COUPE", ".", "CAFE OU EAU", "BOISSON 33CL", "DIVERS VIENNOISERIE", "DIVERS PATISSERIE", "DIVERS BOULANGERIE", "DIVERS CONFISERIE", "DIVERS SANDWICHS", "SUCETTE", "PLATPREPARE", "PLATPREPARE6,50",
        "PLATPREPARE7,00", "PLATPREPARE5,50", "PLATPREPARE6,00", "TRAITEUR", "FORMULE SANDWICH", "FORMULE PLAT PREPARE", "FORMULE PATE", "THE", "ARTICLE 295", "CONFITURE", "CARAMEL NOIX", "SACHET DE CROUTON",
        "RESERVATION", "BOTTEREAU", "GUERANDE", "TUILE", "EMPLACEMENT"}


def rede() -> pd.DataFrame:
    d = pd.read_csv(BRUTOS / "ddop" / "bakery_data.csv", parse_dates=["date"])
    d["qtd"] = pd.read_csv(BRUTOS / "ddop" / "bakery_target.csv").demand
    d = d.rename(columns=dict(date="data", store="loja", product="item", is_holiday="feriado", is_schoolholiday="ferias", rain="chuva", temperature="temp", promotion_currentweek="promo"))
    return d.assign(base="rede")


def francesa() -> tuple[pd.DataFrame, pd.DataFrame]:
    v = pd.read_csv(BRUTOS / "francesa" / "Bakery sales.csv", parse_dates=["date"])
    v = v[~v.article.isin(FORA)]
    # devoluções e cancelamentos vêm com quantidade negativa e abatem a venda do dia
    p = v.pivot_table(index="date", columns="article", values="Quantity", aggfunc="sum").asfreq("D").clip(lower=0)
    d = p.stack(future_stack=True).rename("qtd").reset_index().rename(columns=dict(date="data", article="item"))
    d["qtd"] = d.qtd.fillna(0)
    f = {pd.Timestamp(k) for k in feriados("França", (2021, 2022))}
    d = d.assign(base="francesa", loja=1, feriado=d.data.isin(f).astype(int), ferias=0, promo=0, chuva=np.nan, temp=np.nan)
    horas = v.assign(hora=v.time.str[:2].astype(int) + v.time.str[3:5].astype(int) / 60).rename(columns=dict(date="data", article="item", Quantity="qtd"))[["data", "hora", "item", "qtd"]]
    return d, horas


def restaurante() -> pd.DataFrame:
    a, b = pd.read_csv(BRUTOS / "ddop" / "yaz_data.csv", parse_dates=["date"]), pd.read_csv(BRUTOS / "ddop" / "yaz_target.csv")
    d = pd.concat([a[["date", "is_holiday", "rain", "temperature"]], b], axis=1).melt(["date", "is_holiday", "rain", "temperature"], var_name="item", value_name="qtd")
    return d.rename(columns=dict(date="data", is_holiday="feriado", rain="chuva", temperature="temp")).assign(base="restaurante", loja=1, ferias=0, promo=0)


def main() -> None:
    PROC.mkdir(parents=True, exist_ok=True)
    f, horas = francesa()
    d = pd.concat([rede(), f, restaurante()], ignore_index=True)
    d["item"] = d.item.astype(str)
    d["aberto"] = (d.groupby(["base", "loja", "data"]).qtd.transform("sum") > 0).astype(int)
    d = d[COLS].sort_values(["base", "loja", "item", "data"]).reset_index(drop=True)
    assert not d.duplicated(["base", "loja", "item", "data"]).any()
    d.to_parquet(PROC / "vendas.parquet", index=False)
    horas.to_parquet(PROC / "francesa_horas.parquet", index=False)
    r = {b: dict(lojas=int(x.loja.nunique()), itens=int(x.item.nunique()), inicio=str(x.data.min().date()), fim=str(x.data.max().date()), dias=int(x.data.nunique()), linhas=int(len(x)), unidades=float(x.qtd.sum())) for b, x in d.groupby("base")}
    (RELATORIOS / "dados.json").write_text(json.dumps(r, indent=1, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(r, indent=1))


if __name__ == "__main__":
    main()
