"""Ficha de produção de amanhã: do arquivo de vendas à quantidade de cada item."""
import hashlib
import io
from html import escape

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from comum import RAIZ, SEMANA, aprender, data, ler, modelo, n, pct
from estilo import TRIGO, VERDE, VINHO, grafico, nota, numeros, topo
from fornada import decisao as D, previsao as P
from fornada.calendario import PAISES
from fornada.leitura import Erro, montar

topo("Quanto produzir amanhã", "Envie as vendas da loja e receba a quantidade de cada item para o próximo dia aberto, com a sobra e a falta esperadas.")

FONTES = {"Exemplo simulado": ("exemplo_padaria_rotisseria.csv", "Brasil"), "Loja real da Alemanha": ("exemplo_loja_real_alemanha.csv", "Alemanha"), "Meu arquivo": (None, "Brasil")}
# as escolhas continuam valendo quando a pessoa visita outra página e volta
g = st.session_state.setdefault("guardado", {})
fonte = st.segmented_control("De onde vêm as vendas", list(FONTES), default=g.get("fonte", "Exemplo simulado"), key="fonte", width="stretch") or "Exemplo simulado"
g["fonte"] = fonte
arq, pais0 = FONTES[fonte]
if arq:
    conteudo, nome = (RAIZ / "dados_app" / arq).read_bytes(), arq
    st.caption("Padaria e rotisseria fictícia: vendas, preços e custos foram simulados, com a variação de um dia para o outro medida em lojas reais." if fonte == "Exemplo simulado"
               else "Vendas reais de uma loja da rede alemã, que ficou fora do treino do modelo. A base pública identifica os produtos só por número e não traz preços.")
else:
    up = st.file_uploader("Planilha de vendas (CSV ou Excel)", type=["csv", "xlsx", "txt"], key="envio", help="Colunas obrigatórias: data, item e quantidade. O arquivo não é gravado.")
    if up:
        g["arquivo"] = (up.getvalue(), up.name)
    if "arquivo" not in g:
        nota("Ainda não tem a planilha?", "Baixe um arquivo de exemplo na página “Exemplos e formato” e envie aqui para ver o caminho completo.")
        st.page_link("paginas/exemplos.py", label="Abrir exemplos e formato", icon=":material/table_view:")
        st.stop()
    conteudo, nome = g["arquivo"]
    st.caption(f"Arquivo em uso: {nome}")

try:
    with st.spinner("Lendo as vendas..."):
        d = ler(conteudo, nome)
    lojas = sorted(d.loja.unique())
    c = st.columns(4)
    loja = c[0].selectbox("Loja", lojas, key=f"loja_{nome}", disabled=len(lojas) == 1)
    pais = c[1].selectbox("Feriados nacionais", list(PAISES), index=list(PAISES).index(pais0), key=f"pais_{fonte}")
    b = montar(d, loja, pais)
except Erro as e:
    st.error(str(e), icon=":material/error:")
    st.stop()
m = modelo()
if not P.ativos(b).any():
    st.error("Nenhum item teve venda regular nas últimas quatro semanas do arquivo.", icon=":material/error:")
    st.stop()

prox = P.proximo_dia(b)
opcoes = list(range(b["n"], b["n"] + 7))
dia = c[2].selectbox("Dia da produção", opcoes, index=opcoes.index(prox) if prox in opcoes else 0, format_func=lambda i: data(b["dias"][i]), key=f"dia_{nome}_{loja}_{pais}")
tem_custo = bool(np.isfinite(b["preco"]).any() and np.isfinite(b["custo"]).any())
modo = c[3].selectbox("Como decidir", ["Pela chance de não faltar"] + (["Pelo maior lucro esperado"] if tem_custo else []), key=f"modo_{fonte}",
                      help="O maior lucro usa o preço e o custo do arquivo. Sem essas colunas, só aparece a primeira opção.")
c1, c2 = st.columns([3, 1], vertical_alignment="bottom")
if modo.startswith("Pela"):
    nivel = c1.slider("Chance de cada item bastar para o dia todo", 50, 97, 80, format="%d%%", key="nivel") / 100
else:
    nivel = None
    c1.caption("Cada item recebe a própria margem de segurança: quem dá mais lucro por unidade e custa pouco para sobrar pode ter folga maior.")
nome_fer = b["nome_feriado"].get(b["dias"][dia].date())
local = c2.checkbox("É feriado na cidade", value=False, key=f"local_{dia}", disabled=bool(nome_fer))
if nome_fer:
    st.info(f"{data(b['dias'][dia]).capitalize()} é feriado nacional: {nome_fer}. Em feriado, o erro costuma ser maior.", icon=":material/event:")
if dia > prox:
    st.info("Há dias abertos entre a última venda do arquivo e o dia escolhido. Quanto mais longe, menos exata é a previsão.", icon=":material/schedule:")
if b["n"] < 180:
    st.info(f"O arquivo tem {b['n']} dias. Com um ano de vendas, o modelo também enxerga a época do ano.", icon=":material/history:")

with st.spinner("Aprendendo com as vendas da loja..."):
    ajuste, X, Q = aprender(f"{nome}|{hashlib.sha256(conteudo).hexdigest()}|{loja}|{pais}", b)
x, q = P.prever(m, b, dia, local, ajuste)
qs = m.quantis
if nivel is None:
    pc, cc = b["preco"][x.serie], b["custo"][x.serie]
    niveis = np.where(np.isfinite(pc) & np.isfinite(cc), D.nivel_economico(np.nan_to_num(pc), np.nan_to_num(cc, nan=1)), 0.8)
else:
    niveis = np.full(len(x), nivel)
itens = np.array(b["itens"])[x.serie]

quadro, ficha_aqui = st.container(), st.container()
with st.expander("Ajustar lotes e quantidades", icon=":material/edit:"):
    st.caption("Se o item sai em assadeiras, informe quantas unidades há em cada uma. Para mudar a sugestão, escreva a quantidade que você vai produzir.")
    ed = st.data_editor(pd.DataFrame({"Item": itens, "Unidades por lote": 1, "Vou produzir": pd.array([None] * len(itens), dtype="Int64")}), hide_index=True, width="stretch", disabled=["Item"], key=f"ed_{nome}_{loja}_{dia}",
                        column_config={"Unidades por lote": st.column_config.NumberColumn(min_value=1, max_value=1000, step=1, required=True), "Vou produzir": st.column_config.NumberColumn(min_value=0, max_value=100000, step=1, help="Vazio: vale a sugestão")})
f = P.ficha(b, x, q, qs, niveis, ed["Unidades por lote"].fillna(1).to_numpy(float))
f["sugerido"] = f.produzir
man = ed["Vou produzir"].astype("Float64").to_numpy(float, na_value=np.nan)
f["mudou"] = np.isfinite(man) & (np.nan_to_num(man) != f.sugerido)
f["produzir"] = np.where(np.isfinite(man), np.nan_to_num(man), f.produzir).astype(int)
e = D.esperado(q, qs, f.produzir.to_numpy(float))
f["sobra"], f["falta"], f["acaba"] = e["sobra"], e["falta"], e["acaba"]
f = f.sort_values("procura", ascending=False).reset_index(drop=True)

reais = tem_custo and f.preco.notna().all() and f.custo.notna().all()
aviso = " (valores simulados)" if fonte == "Exemplo simulado" else ""
with quadro:
    tot = f.procura.sum()
    numeros([
        ("A produzir", n(f.produzir.sum()), f"unidades, em {len(f)} itens", ""),
        ("Procura provável", n(tot), "unidades, na média do que pode ocorrer", ""),
        ("Sobra esperada", n(f.sobra.sum()), f"{pct(100 * f.sobra.sum() / tot)} da procura" + (f", ou R$ {n((f.sobra * f.custo).sum())} de custo{aviso}" if reais else ""), "t"),
        ("Falta esperada", n(f.falta.sum()), f"{pct(100 * f.falta.sum() / tot, 1)} da procura" + (f", ou R$ {n((f.falta * (f.preco - f.custo)).sum())} de margem{aviso}" if reais else ""), "v"),
    ])


def linha(r) -> str:
    ini, fim = min(r.de, r.produzir), max(r.ate, r.produzir, 1)
    p = lambda v: f"{5 + 90 * (v - ini) / max(fim - ini, 1e-9):.1f}%"
    barra = f'<div class="faixa" role="img" aria-label="de {n(r.de)} a {n(r.ate)}"><i style="left:{p(r.de)};width:{90 * (r.ate - r.de) / max(fim - ini, 1e-9):.1f}%"></i><u style="left:{p(r.procura)}"></u><s style="left:{p(r.produzir)}"></s></div>'
    obs = f"<small>sugestão: {n(r.sugerido)}</small>" if r.mudou else ""
    return f'<tr><td>{escape(r["item"])}</td><td class="q">{n(r.produzir)}{obs}</td><td>{n(r.procura)}</td><td>{n(r.de)} a {n(r.ate)}</td><td>{barra}</td><td>{n(r.sobra, 1)}</td><td>{n(r.falta, 1)}</td><td>{pct(100 * r.acaba)}</td></tr>'


with ficha_aqui:
    st.html(f'<div class="ficha"><div class="cab"><b>Ficha de produção</b><span>{data(b["dias"][dia])}</span></div><table><thead><tr><th>Item</th><th>Produzir</th><th>Procura provável</th><th>Em 8 de cada 10 dias</th><th></th>'
            '<th>Sobra esperada</th><th>Falta esperada</th><th>Chance de acabar</th></tr></thead><tbody>' + "".join(linha(r) for _, r in f.iterrows()) + "</tbody></table>"
            '<div class="leg"><span><i style="width:26px;height:6px;border-radius:3px;background:#a9d1c1"></i>Faixa de 8 em cada 10 dias</span><span><i style="width:3px;height:14px;background:#1f7f5f"></i>Procura provável</span>'
            '<span><i style="width:12px;height:12px;border-radius:50%;background:#c77f0a"></i>Quantidade a produzir</span></div></div>')
    saida = f[["item", "produzir", "procura", "de", "ate", "sobra", "falta", "acaba"]].copy()
    saida[["procura", "de", "ate", "sobra", "falta"]] = saida[["procura", "de", "ate", "sobra", "falta"]].round(1)
    saida["acaba"] = (100 * saida.acaba).round()
    saida.insert(0, "data", f"{b['dias'][dia]:%d/%m/%Y}")
    saida.columns = ["Data", "Item", "Produzir", "Procura provável", "Faixa: de", "Faixa: até", "Sobra esperada", "Falta esperada", "Chance de acabar (%)"]
    bx = io.BytesIO()
    saida.to_excel(bx, index=False, sheet_name="Produção")
    d1, d2 = st.columns(2)
    d1.download_button("Baixar ficha em Excel", bx.getvalue(), f"producao_{b['dias'][dia]:%Y-%m-%d}.xlsx", icon=":material/download:", width="stretch", key="bx")
    d2.download_button("Baixar ficha em CSV", saida.to_csv(index=False, sep=";", decimal=",").encode("utf-8-sig"), f"producao_{b['dias'][dia]:%Y-%m-%d}.csv", "text/csv", icon=":material/download:", width="stretch", key="bc")
fora = [k for k, a in zip(b["itens"], P.ativos(b)) if not a]
if fora:
    st.caption(f"Fora da ficha por quase não venderem nas últimas quatro semanas: {', '.join(fora[:12])}{' e outros' if len(fora) > 12 else ''}.")

st.subheader("Um item de perto")
item = st.selectbox("Item", f["item"], key=f"item_{nome}_{loja}")
r = f[f["item"] == item].iloc[0]
s, k = int(r.serie), int(np.flatnonzero(x.serie.to_numpy() == r.serie)[0])
esq, dir_ = st.columns(2)
with esq.container(border=True, height="stretch", key="caixa_a"):
    a = max(0, b["n"] - 56)
    dd, v, corr = b["dias"][a:b["n"]], b["bruto"][s, a:b["n"]], b["venda"][s, a:b["n"]]
    st.markdown("**Vendas das últimas oito semanas e previsão**")
    fig = go.Figure(go.Bar(x=dd, y=np.where(b["aberto"][a:], v, np.nan), marker_color="#a9d1c1", name="Vendido", customdata=[SEMANA[z.weekday()] for z in dd], hovertemplate="%{customdata}, %{x|%d/%m}: %{y:,.0f}<extra></extra>"))
    if (corr > v + 0.5).any():
        fig.add_bar(x=dd, y=np.where(corr > v + 0.5, corr - v, np.nan), marker_color=VINHO, opacity=0.55, name="Procura não atendida (estimada)", hovertemplate="%{x|%d/%m}: mais %{y:,.0f}<extra></extra>")
    fig.add_scatter(x=[b["dias"][dia]], y=[r.procura], mode="markers", marker=dict(color=VERDE, size=11), error_y=dict(type="data", symmetric=False, array=[r.ate - r.procura], arrayminus=[r.procura - r.de], color=VERDE, thickness=2, width=5), name="Previsão e faixa",
                    hovertemplate=f"previsão: {n(r.procura)}, de {n(r.de)} a {n(r.ate)}<extra></extra>")
    fig.update_layout(barmode="stack", bargap=0.25)
    fig.update_xaxes(tickformat="%d/%m", showgrid=False)
    grafico(fig, 330, "g_item")
with dir_.container(border=True, height="stretch", key="caixa_b"):
    st.markdown("**O que muda se produzir mais ou menos**")
    alvo = np.unique(np.linspace(max(1, r.de * 0.8), r.ate * 1.2, 40).round())
    z = D.esperado(np.repeat(q[[k]], len(alvo), 0), qs, alvo)
    fig = go.Figure()
    fig.add_scatter(x=alvo, y=z["sobra"], line=dict(color=TRIGO, width=2.5), name="Sobra esperada", hovertemplate="sobra: %{y:,.1f}<extra></extra>")
    fig.add_scatter(x=alvo, y=z["falta"], line=dict(color=VINHO, width=2.5), name="Falta esperada", hovertemplate="falta: %{y:,.1f}<extra></extra>")
    fig.add_vline(x=int(r.produzir), line=dict(color=VERDE, width=2, dash="dot"))
    fig.update_layout(hovermode="x unified")
    fig.update_xaxes(title="unidades produzidas")
    grafico(fig, 330, "g_troca")

st.subheader("Como o modelo teria ido nesta loja")
if len(X) < 20 or X.y.sum() <= 0:
    st.write("Ainda não há dias suficientes no arquivo para esta conferência.")
else:
    nv = nivel or 0.8
    t = P.comparar(X, Q, qs, nv)
    dias_c = X.t.nunique()
    st.write(f"O aplicativo refez a previsão de cada um dos últimos {dias_c} dias abertos, só com o que se sabia na véspera, e comparou com o que ocorreu. A regra usada na comparação é a média das últimas quatro semanas no mesmo dia da semana, com a margem que daria a mesma falta.")
    dif = 100 * (1 - t["sobra"] / t["sobra_regra"]) if t["sobra_regra"] > 0 else 0
    numeros([
        ("Sobra com o modelo", pct(t["sobra"], 1), f"da procura, com {pct(t['falta'], 1)} de falta", ""),
        ("Sobra com a regra", pct(t["sobra_regra"], 1), "da procura, com a mesma falta", "t"),
        ("Diferença", f"{n(abs(dif))}%", "menos sobra com o modelo" if dif >= 0 else "mais sobra com o modelo: nesta loja, a regra foi melhor", "" if dif >= 0 else "v"),
        ("Erro por item e dia", pct(t["erro"], 1), f"a regra errou {pct(t['erro_regra'], 1)}", ""),
    ])
    st.caption("O modelo foi ajustado às vendas desta loja, porque isso reduziu o erro nas últimas semanas." if ajuste.peso else "Foi usado o modelo geral: nas últimas semanas, ajustá-lo a esta loja não reduziu o erro ou não havia vendas suficientes.")
    tot_d = X.assign(p=Q[:, int(np.argmin(np.abs(qs - 0.5)))]).groupby("t")[["y", "p"]].sum()
    dt = b["dias"][0] + pd.to_timedelta(tot_d.index - P.FOLGA, unit="D")
    with st.container(border=True, key="caixa"):
        st.markdown("**Total de unidades por dia**")
        fig = go.Figure()
        fig.add_scatter(x=dt, y=tot_d.y, mode="lines+markers", line=dict(color=TRIGO, width=2), marker=dict(size=7), name="Ocorrido", hovertemplate="ocorrido: %{y:,.0f}<extra></extra>")
        fig.add_scatter(x=dt, y=tot_d.p, mode="lines+markers", line=dict(color=VERDE, width=2), marker=dict(size=7, symbol="diamond"), name="Previsto na véspera", hovertemplate="previsto: %{y:,.0f}<extra></extra>")
        fig.update_layout(hovermode="x unified")
        fig.update_xaxes(tickformat="%d/%m")
        fig.update_yaxes(rangemode="tozero")
        grafico(fig, 300, "g_conf")
    obs = "Nos dias em que um item acabou antes da hora, a comparação usa a procura estimada. " if np.isfinite(b["hora"]).any() else ""
    st.caption(obs + ("Como as vendas deste exemplo são simuladas, os números mostram o funcionamento, não um ganho real. O desempenho em lojas reais está na página “Resultados”." if fonte == "Exemplo simulado" else "São poucas semanas: o número serve de indício, não de garantia."))
