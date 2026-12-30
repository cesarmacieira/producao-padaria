"""Lê a planilha de vendas da loja (CSV ou Excel) e devolve o painel que o modelo usa."""
from __future__ import annotations

import io
import re
import unicodedata

import numpy as np
import pandas as pd

from fornada.calendario import feriados
from fornada.ruptura import completar, corrigir

NOMES = {
    "data": {"data", "date", "dia", "dt", "data_venda", "data_da_venda"},
    "item": {"item", "produto", "article", "product", "descricao", "nome", "sku", "mercadoria"},
    "qtd": {"quantidade", "qtd", "qtde", "quantity", "vendas", "venda", "unidades", "qtd_vendida", "quantidade_vendida"},
    "loja": {"loja", "store", "filial", "unidade", "loja_id"},
    "hora": {"hora", "time", "horario", "hora_venda"},
    "preco": {"preco", "preco_unitario", "unit_price", "valor_unitario", "preco_venda"},
    "custo": {"custo", "custo_unitario", "cost"},
    "acabou": {"acabou_as", "acabou", "hora_que_acabou", "esgotou_as", "esgotou"},
}
DIAS_MIN, MAX_LINHAS, MAX_SERIES = 35, 1_500_000, 400


class Erro(ValueError):
    """Problema no arquivo, com uma mensagem que a pessoa consegue resolver."""


def _limpo(s) -> str:
    s = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().lower().strip()
    return re.sub(r"[^a-z0-9]+", "_", s).strip("_")


def numero(s: pd.Series) -> pd.Series:
    """Aceita 1.234,50, 1234.5, R$ 3,20 e número puro."""
    if pd.api.types.is_numeric_dtype(s):
        return s.astype(float)
    t = s.astype(str).str.replace(r"[^\d,.\-]", "", regex=True)
    virg = t.str.contains(",", regex=False)
    t = t.where(~virg, t.str.replace(".", "", regex=False).str.replace(",", ".", regex=False))
    return pd.to_numeric(t, errors="coerce")


def _data(s: pd.Series) -> pd.Series:
    if pd.api.types.is_datetime64_any_dtype(s):
        return s.dt.normalize()
    t = s.astype(str).str.strip().str[:10]
    iso = t.str.match(r"^\d{4}-\d{2}-\d{2}$")
    r = pd.Series(pd.NaT, s.index, dtype="datetime64[ns]")
    r[iso] = pd.to_datetime(t[iso], format="%Y-%m-%d", errors="coerce")
    resto = t[~iso].str.replace("-", "/").str.replace(".", "/")
    r[~iso] = pd.to_datetime(resto, format="%d/%m/%Y", errors="coerce").fillna(pd.to_datetime(resto.str[:8], format="%d/%m/%y", errors="coerce"))
    return r


def _hora(s: pd.Series) -> pd.Series:
    """'14:30', '14h', 14 ou hora do Excel viram a hora cheia."""
    if pd.api.types.is_numeric_dtype(s):
        v = s.astype(float)
        return np.floor(v.where(v >= 1, v * 24)).where(lambda z: z.between(0, 23))
    return pd.to_numeric(s.astype(str).str.extract(r"^\s*(\d{1,2})(?:\s*[:hH]|\s*$|\.0)")[0], errors="coerce").where(lambda z: z.between(0, 23))


def ler(conteudo: bytes, nome: str) -> pd.DataFrame:
    """Tabela com as colunas data, item, qtd e, se houver, loja, hora, preco, custo e acabou."""
    try:
        if nome.lower().endswith((".xlsx", ".xlsm")):
            d = pd.read_excel(io.BytesIO(conteudo), nrows=MAX_LINHAS + 1)
        else:
            try:
                txt = conteudo.decode("utf-8-sig")
            except UnicodeDecodeError:
                txt = conteudo.decode("latin-1")
            cab = txt.split("\n", 1)[0]
            d = pd.read_csv(io.StringIO(txt), sep=max(";\t,", key=cab.count), dtype=str, nrows=MAX_LINHAS + 1)
    except Exception as e:
        raise Erro("Não foi possível abrir o arquivo. Envie um CSV ou uma planilha do Excel (.xlsx).") from e
    if len(d) > MAX_LINHAS:
        raise Erro(f"O arquivo passa de {MAX_LINHAS:,} linhas. Some as vendas por dia e item antes de enviar.".replace(",", "."))
    lim = {c: _limpo(c) for c in d.columns}
    troca, usados = {}, set()
    for alvo, nomes in NOMES.items():
        c = next((c for c, l in lim.items() if l in nomes and c not in usados), None)
        if c is not None:
            troca[c] = alvo
            usados.add(c)
    falta = [n for n, a in (("data", "data"), ("item", "item"), ("quantidade", "qtd")) if a not in troca.values()]
    if falta:
        raise Erro(f"Faltam colunas no arquivo: {', '.join(falta)}. Colunas encontradas: {', '.join(map(str, d.columns[:12]))}.")
    d = d.rename(columns=troca)[list(troca.values())]
    d["data"], d["qtd"] = _data(d["data"]), numero(d["qtd"])
    ruins = d["data"].isna() | d["qtd"].isna() | d["item"].isna()
    if ruins.mean() > 0.05:
        i = int(np.flatnonzero(ruins)[0]) + 2
        raise Erro(f"{ruins.mean():.0%} das linhas têm data, item ou quantidade que não pude ler. A primeira é a linha {i}. Use datas como 31/12/2026.")
    d = d[~ruins].copy()
    d["item"] = d["item"].astype(str).str.strip()
    d["loja"] = d["loja"].astype(str).str.strip() if "loja" in d else "Loja única"
    for c in ("preco", "custo"):
        if c in d:
            d[c] = numero(d[c])
    for c in ("hora", "acabou"):
        if c in d:
            d[c] = _hora(d[c])
    if d.empty:
        raise Erro("O arquivo não tem nenhuma venda.")
    d.attrs["descartadas"] = int(ruins.sum())
    return d


def montar(d: pd.DataFrame, loja: str, pais: str = "Brasil", frente: int = 9, abre: int = 7, fecha: int = 19) -> dict:
    """Uma loja em formato de calendário: venda corrigida, dias abertos, feriados e resumo dos dias com falta."""
    d = d[d.loja == loja]
    ini, fim = d.data.min(), d.data.max()
    dias = pd.date_range(ini, fim + pd.Timedelta(days=frente))
    n = (fim - ini).days + 1
    if n < DIAS_MIN:
        raise Erro(f"Há só {n} dias de vendas desta loja. São necessários pelo menos {DIAS_MIN}, e um ano é o ideal.")
    if n > 3700:
        raise Erro("As datas do arquivo cobrem mais de dez anos. Confira se há datas digitadas errado.")
    itens = sorted(d.item.unique())
    if len(itens) > MAX_SERIES:
        raise Erro(f"Esta loja tem {len(itens)} itens. O limite do piloto é {MAX_SERIES}: envie só os itens de produção própria.")
    i, j = d.item.map({k: a for a, k in enumerate(itens)}).to_numpy(), (d.data - ini).dt.days.to_numpy()
    V = np.zeros((len(itens), n))
    np.add.at(V, (i, j), d.qtd.to_numpy())
    V = V.clip(0)
    ab = V.sum(0) > 0
    bruto, hora = V.copy(), np.full(V.shape, np.nan)
    dow = dias.dayofweek.to_numpy()
    if "acabou" in d and d.acabou.notna().any():
        k = d.acabou.notna().to_numpy()
        hora[i[k], j[k]] = d.acabou.to_numpy()[k]
        if "hora" in d and d.hora.notna().mean() > 0.95:
            H = np.zeros((*V.shape, 24))
            h = d.hora.notna().to_numpy()
            np.add.at(H, (i[h], j[h], d.hora[h].astype(int).to_numpy()), d.qtd.to_numpy()[h])
            V, hora = corrigir(H.clip(0), ab, dow[:n], hora)
        else:
            V, hora = _sem_horas(V, ab, dow[:n], hora, abre, fecha)
    fer = feriados(pais, range(ini.year, dias[-1].year + 1))
    preco = lambda c: d.dropna(subset=[c]).sort_values("data").groupby("item")[c].last().reindex(itens).to_numpy(float) if c in d else np.full(len(itens), np.nan)
    return dict(itens=itens, dias=dias, n=n, venda=V, bruto=bruto, hora=hora, aberto=ab, dow=dow, feriado=np.array([x.date() in fer for x in dias], float),
                nome_feriado={k: v for k, v in fer.items()}, preco=preco("preco"), custo=preco("custo"))


def _sem_horas(V, ab, dow, hora, abre, fecha):
    """Sem a venda por hora, supõe-se que as vendas se espalham por igual entre a abertura e o fechamento."""
    P, falta = V.copy(), ~np.isnan(hora)
    out = np.full(V.shape, np.nan)
    for d in np.flatnonzero(falta.any(0)):
        a = max(0, d - 56)
        w = ab[a:d] & ~falta[:, a:d]
        m = w & (dow[a:d] == dow[d])
        w = np.where((m.sum(1) >= 3)[:, None], m, w)
        k = w.sum(1)
        u = (V[:, a:d] * w).sum(1) / np.maximum(k, 1)
        parte = np.clip((hora[:, d] - abre + 0.5) / max(fecha - abre, 1), 0.05, 1)
        ok = falta[:, d] & (k >= 3) & (parte < 1)
        e = completar(V[:, d], u * parte, u * (1 - parte))
        P[ok, d], out[ok, d] = e[ok], hora[ok, d]
    return P, out
