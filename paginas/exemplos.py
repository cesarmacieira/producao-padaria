"""Arquivos de exemplo para baixar e o formato aceito no envio."""
import pandas as pd
import streamlit as st

from comum import RAIZ
from estilo import nota, passos, topo

topo("Exemplos e formato", "Baixe um arquivo pronto, envie na página “Ficha de amanhã” e veja o caminho completo. Depois, troque pelos dados da sua loja.")
passos([("Baixe um exemplo", "Escolha um dos arquivos abaixo."), ("Envie", "Na página “Ficha de amanhã”, marque “Meu arquivo” e envie a planilha."), ("Leia a ficha", "A quantidade de cada item aparece na hora. Mude a chance de não faltar e veja a sobra mudar.")])

EX = [("Padaria e rotisseria, por dia", "exemplo_padaria_rotisseria.xlsx", "Dados simulados. 14 itens, de outubro de 2025 a novembro de 2026, com preço, custo e a hora em que o item acabou."),
      ("Padaria e rotisseria, por hora", "exemplo_venda_por_hora.csv", "A mesma loja simulada, com a venda de cada hora, de junho a novembro de 2026. A correção dos dias com falta fica mais precisa."),
      ("Loja real da rede alemã", "exemplo_loja_real_alemanha.csv", "Dados reais de três produtos, de janeiro de 2018 a abril de 2019. Ao enviar, escolha os feriados da Alemanha.")]
for i, (col, (tit, arq, txt)) in enumerate(zip(st.columns(3), EX)):
    with col.container(border=True, height="stretch", key=f"caixa_{i}"):
        with st.container(height="stretch"):
            st.markdown(f"#### {tit}")
            st.write(txt)
        st.download_button("Baixar " + ("em Excel" if arq.endswith("xlsx") else "em CSV"), (RAIZ / "dados_app" / arq).read_bytes(), arq, icon=":material/download:", width="stretch", key=arq)
st.page_link("paginas/ficha.py", label="Ir para a ficha de amanhã", icon=":material/upload_file:")

st.subheader("Colunas do arquivo")
st.write("Uma linha por item e dia já basta. Também servem os cupons do caixa, com uma linha por venda: o aplicativo soma tudo. A ordem das colunas não importa.")
st.table(pd.DataFrame([
    ["data", "Sim", "31/12/2026", "Dia da venda"], ["item", "Sim", "Pão de queijo", "Nome ou código do produto"], ["quantidade", "Sim", "148", "Unidades vendidas; quilos também servem"],
    ["loja", "Não", "Centro", "Permite escolher a loja, se houver mais de uma"], ["hora", "Não", "14:30", "Hora da venda; melhora a correção dos dias com falta"],
    ["acabou_as", "Não", "17", "Hora em que o item acabou naquele dia; vazio se não acabou"], ["preco", "Não", "4,50", "Preço de venda por unidade"], ["custo", "Não", "1,60", "Custo por unidade que sobra; com o preço, permite decidir pelo lucro"],
], columns=["Coluna", "Obrigatória", "Exemplo", "O que é"]).set_index("Coluna"))
st.subheader("Cuidados")
st.markdown("- São necessários pelo menos 35 dias de vendas. Um ano é o ideal.\n- Dia sem nenhuma venda é tratado como loja fechada. Item sem linha em um dia aberto conta como zero.\n"
            "- Envie só o que a loja produz. Bebida e revenda não precisam de fornada.\n- Nomes parecidos, como “venda”, “qtd” e “produto”, também são reconhecidos.")
nota("Anote quando o item acaba.", "É a informação que mais falta nas lojas. Sem ela, um dia em que o pão acabou às 16 h parece um dia de pouca procura, e a produção seguinte sai pequena de novo.")
