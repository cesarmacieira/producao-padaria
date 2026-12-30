"""App do piloto: quanto produzir amanhã de cada item da padaria e da rotisseria.

Rodar:  streamlit run app.py
"""
import streamlit as st

from estilo import CSS, MARCA, SIMBOLO, rodape

st.set_page_config(page_title="Fornada de amanhã", page_icon=SIMBOLO, layout="wide")
st.html(CSS)
st.logo(MARCA, size="large")
paginas = [
    st.Page("paginas/ficha.py", title="Ficha de amanhã", default=True),
    st.Page("paginas/exemplos.py", title="Exemplos e formato"),
    st.Page("paginas/resultados.py", title="Resultados"),
    st.Page("paginas/como_funciona.py", title="Como funciona"),
    st.Page("paginas/documentacao.py", title="Documentação"),
]
st.navigation(paginas, position="top").run()
rodape()
