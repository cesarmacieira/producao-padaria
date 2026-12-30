"""Medição no período de teste, em lojas que o modelo nunca viu."""
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from comum import BASES, REGRAS, SEMANA, n, pct, relatorio
from estilo import TRIGO, VERDE, grafico, nota, numeros, topo

av, fa = relatorio("avaliacao"), relatorio("falta")
topo("Resultados", "O que o modelo acertou e errou em dias que ele não viu, em lojas que também ficaram fora do treino. É a mesma situação de uma loja nova que envia o próprio arquivo.")
base = st.segmented_control("Base de teste", list(BASES), format_func=BASES.get, default="rede", key="base", width="stretch") or "rede"
a = av[base]
mes = lambda t: f"{t[5:7]}/{t[:4]}"
melhor, d5 = a["melhor_regra"], a["decisao"]["5"]
st.caption(f"Teste de {mes(a['inicio'])} a {mes(a['fim'])}: {n(a['n'])} previsões, {a['lojas']} {'lojas' if a['lojas'] > 1 else 'loja'} e {a['itens']} itens, com {n(a['media'])} unidades por item e dia, em média.")
ic, e = a["erro_ic"]["modelo_loja_nova"], a["erro"]
numeros([
    ("Erro por item e dia", pct(e["modelo_loja_nova"], 1), f"entre {n(ic[0], 1)}% e {n(ic[1], 1)}%; a melhor regra errou {pct(e[melhor], 1)}", ""),
    ("Erro no total da loja por dia", pct(a["erro_loja"]["modelo_loja_nova"], 1), f"a mesma regra errou {pct(a['erro_loja'][melhor], 1)}", ""),
    ("Sobra, com 5% de falta", pct(d5["modelo"], 1), f"da procura; com a melhor regra, {pct(d5['regra'], 1)}", "t"),
    ("Redução da sobra", pct(d5["corte"]), f"com a mesma falta; intervalo de 95%: {n(d5['corte_ic'][0])}% a {n(d5['corte_ic'][1])}%", "t"),
])
st.caption({"rede": f"Sem o ajuste à loja, o erro seria de {pct(e['modelo_geral'], 1)}, quase o mesmo.", "francesa": f"Sem o ajuste à loja, o erro seria de {pct(e['modelo_geral'], 1)}. O movimento dobra no verão, e é a própria loja que ensina isso ao modelo. Mesmo assim, a falta passou do esperado, sobretudo em maio e julho, quando o movimento muda depressa.",
            "restaurante": "O ganho é menor aqui: a média de quatro semanas já funciona bem. A base registra porções dos ingredientes principais."}[base])
esq, dir_ = st.columns(2)
with esq.container(border=True, height="stretch", key="caixa_1"):
    st.markdown("**Sobra e falta andam juntas**")
    st.caption("Cada ponto é uma margem de segurança. Mais baixo é melhor.")
    fig = go.Figure()
    for nome, cor, rot in ((d5["melhor_regra"], TRIGO, "Melhor regra"), ("modelo", VERDE, "Modelo")):
        c = pd.DataFrame(a["curva"][nome], columns=["sobra", "falta"]).query("falta <= 20 and sobra <= 60")
        fig.add_scatter(x=c.falta, y=c.sobra, mode="lines+markers", line=dict(color=cor, width=2.5), marker=dict(size=7), name=rot, hovertemplate="falta %{x:.1f}% · sobra %{y:.1f}%<extra>" + rot + "</extra>")
    fig.update_xaxes(title="falta (% da procura)", rangemode="tozero")
    fig.update_yaxes(title="sobra (% da procura)", rangemode="tozero")
    grafico(fig, 360, "c1")
with dir_.container(border=True, height="stretch", key="caixa_2"):
    st.markdown("**Erro mês a mês**")
    st.caption("Porcentagem da procura, por item e dia.")
    m = a["por_mes"]
    fig = go.Figure()
    for k, cor, rot in (("regra", TRIGO, "Melhor regra"), ("modelo", VERDE, "Modelo")):
        fig.add_scatter(x=[mes(x) for x in m], y=[v[k] for v in m.values()], mode="lines+markers", line=dict(color=cor, width=2.5), marker=dict(size=8), name=rot, hovertemplate="%{y:.1f}%<extra>" + rot + "</extra>")
    fig.update_layout(hovermode="x unified")
    fig.update_yaxes(rangemode="tozero", ticksuffix="%")
    fig.update_xaxes(type="category")
    grafico(fig, 360, "c2")

st.subheader("Onde erra mais e onde erra menos")
corte = st.segmented_control("Separar por", ["Volume de venda", "Item", "Dia da semana", "Feriado"] + (["Loja"] if a["por_loja"] else []), default="Volume de venda", key="corte") or "Volume de venda"
t = {"Volume de venda": a["por_volume"], "Item": a["por_item"], "Dia da semana": a["por_dia"], "Feriado": a["por_feriado"], "Loja": a["por_loja"]}[corte]
rot = {"Volume de venda": lambda k: f"{k} por dia", "Dia da semana": lambda k: SEMANA[int(k)], "Feriado": lambda k: "feriado" if k == "1" else "dia comum", "Loja": lambda k: f"loja {k}", "Item": lambda k: f"Produto {k}" if k.isdigit() else k.capitalize()}[corte]
ordem = ["até 10", "10 a 20", "20 a 50", "50 a 100", "mais de 100"]
ks = sorted(t, key=lambda k: ordem.index(k) if k in ordem else (-t[k]["media"] if corte in ("Item", "Loja") else k))
st.table(pd.DataFrame([[rot(k), n(t[k]["n"]), n(t[k]["media"], 1), pct(t[k]["modelo"], 1), pct(t[k]["regra"], 1)] for k in ks], columns=[corte, "Previsões", "Média por dia", "Erro do modelo", "Erro da melhor regra"]).set_index(corte))
st.write("Itens de pouca venda têm erro maior em porcentagem. Quem vende 8 por dia pode vender 5 ou 11 sem que nada tenha mudado, e nenhum método elimina essa variação.")

st.subheader("As três bases lado a lado")
st.table(pd.DataFrame([[BASES[k], n(v["n"]), pct(v["erro"]["modelo_loja_nova"], 1), pct(v["erro"][v["melhor_regra"]], 1), pct(v["decisao"]["5"]["modelo"], 1), pct(v["decisao"]["5"]["regra"], 1), pct(v["decisao"]["5"]["corte"])] for k, v in av.items()],
                      columns=["Base", "Previsões", "Erro do modelo", "Erro da melhor regra", "Sobra do modelo", "Sobra da melhor regra", "Redução da sobra"]).set_index("Base"))
st.caption(f"Sobra medida com 5% de falta nos dois casos. Na regra, a margem foi escolhida já conhecendo o resultado do teste, o que a favorece. Regras comparadas: {'; '.join(REGRAS.values()).lower()}.")

st.subheader("Dias em que o item acabou")
fr, pf = fa["frescos"]["teste"], fa["francesa"]
numeros([
    ("Sem correção", pct(fr["sem_correcao"]["erro"]), "de erro ao tomar a venda como se fosse a procura", "v"),
    ("Com a hora em que acabou", pct(fr["sem_venda_por_hora"]["erro"]), "de erro na procura estimada, sem conhecer a venda por hora", "t"),
    ("Com a venda por hora", pct(fr["com_correcao"]["erro"]), "de erro na procura estimada", ""),
])
st.write(f"O teste usou {n(fr['n'])} dias completos de produtos frescos, de lojas reais que registram a falta hora a hora. Cada dia foi cortado em um horário em que itens de fato acabam, e a estimativa foi comparada com a venda do dia inteiro.")
st.write(f"Na padaria francesa, com a falta simulada, prever sem corrigir deixou a produção pequena: a falta foi de {pct(pf['sem_correcao']['falta'], 1)}, contra {pct(pf['com_correcao']['falta'], 1)} com a correção. A sobra subiu de {pct(pf['sem_correcao']['sobra'], 1)} para {pct(pf['com_correcao']['sobra'], 1)}.")

st.subheader("Quanto histórico é preciso")
h = fa["historico"]
st.table(pd.DataFrame([[BASES[k]] + [pct(h[k][c], 1) for c in ("completo", "um_ano", "seis_meses", "oito_semanas", "cinco_semanas", "antes_2", "antes_3", "antes_7")] for k in BASES],
                      columns=["Base", "Tudo", "1 ano", "6 meses", "8 semanas", "5 semanas", "2 dias antes", "3 dias antes", "7 dias antes"]).set_index("Base"))
st.caption("Erro por item e dia do modelo geral, antes do ajuste à loja. As primeiras colunas mudam o tamanho do histórico, com previsão de véspera. As três últimas usam todo o histórico, com mais antecedência. Na rede alemã, foi usado um de cada três dias.")
nota("Leia com cuidado.", "Os números vêm de três bases da Europa e de vendas passadas. Eles mostram o que o método faz em lojas parecidas. O ganho na sua loja só aparece com os seus dados e com o uso no dia a dia.")
