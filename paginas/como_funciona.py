"""Como funciona, em linguagem simples."""
import streamlit as st

from comum import BASES, n, pct, relatorio
from estilo import nota, passos, topo

av, dados, fa = relatorio("avaliacao"), relatorio("dados"), relatorio("falta")
topo("Como funciona", "Das vendas passadas à ficha de produção: o que o aplicativo faz, quanto acerta e o que ele não enxerga.")

st.subheader("O problema")
st.write("Toda noite alguém decide quantos pães, tortas e frangos preparar para o dia seguinte. Se fizer demais, sobra e vai para o lixo. Se fizer de menos, o cliente vai embora sem comprar.")
st.write("A conta costuma ser feita de cabeça ou pela média das últimas semanas. Ela não vê que o movimento mudou, que amanhã é véspera de feriado, nem que na sexta passada o pão acabou às quatro da tarde.")

st.subheader("O caminho até a ficha")
passos([
    ("Ler as vendas", "O aplicativo soma as vendas por item e dia e descobre em que dias a loja abre."),
    ("Corrigir os dias em que faltou", "Se o item acabou às 16 h, a venda do dia é menor que a procura. O aplicativo estima o que ainda seria vendido até o fechamento."),
    ("Comparar com o que é usual", "Cada venda é dividida pelo nível recente do item. Assim, o mesmo modelo serve para o pão francês e para a torta, e também para uma loja nova."),
    ("Prever a procura", "Dois modelos, um de árvores de decisão e uma rede neural, olham o dia da semana, as últimas semanas, o movimento da loja, os feriados e a mesma época do ano anterior. A previsão é a média dos dois."),
    ("Aprender com a sua loja", "O modelo mede o que erra nas suas vendas e tenta se corrigir. A correção só vale se tiver reduzido o erro nas últimas oito semanas."),
    ("Medir a incerteza", "Junto com o valor provável vem uma faixa. Ela diz em que intervalo a venda deve ficar em 8 de cada 10 dias."),
    ("Escolher a quantidade", "Você diz com que chance o item deve bastar para o dia todo, ou deixa o preço e o custo decidirem. A ficha mostra a sobra e a falta esperadas."),
])

st.subheader("Um exemplo com um item")
st.write("O croissant vende em média 40 por sábado, mas em alguns sábados vende 30 e em outros, 52. Produzir 40 faz faltar em metade dos sábados. Produzir 52 quase nunca falta, mas sobra bastante nos dias fracos. A resposta certa depende de quanto custa cada erro.")
st.write("Se o croissant é vendido a R\\$ 10 e custa R\\$ 4, perder uma venda custa R\\$ 6 e jogar um fora custa R\\$ 4. O equilíbrio fica em 6 ÷ (6 + 4) = 60%: a produção deve bastar em 6 de cada 10 sábados. Muitas lojas preferem uma chance maior, porque o cliente que não acha o pão leva junto o resto da compra. Por isso o aplicativo começa em 80%.")

st.subheader("Quanto acerta")
st.write("O teste usou lojas que ficaram fora do treino, em meses que o modelo não viu.")
st.markdown("\n".join(f"- **{BASES[k]}:** erro de {pct(v['erro']['modelo_loja_nova'], 1)} por item e dia; a melhor regra simples errou {pct(v['erro'][v['melhor_regra']], 1)}. Com a mesma falta de 5%, a sobra foi de {pct(v['decisao']['5']['modelo'], 1)}, contra {pct(v['decisao']['5']['regra'], 1)}." for k, v in av.items()))
st.write("O ganho muda de loja para loja. É por isso que a ficha traz, no fim, a conferência com os seus próprios dados.")
st.page_link("paginas/resultados.py", label="Ver todos os resultados", icon=":material/monitoring:")

st.subheader("O que o aplicativo não enxerga")
nota("Ele aprende com o passado da loja.", "O que nunca aconteceu antes, ou que não está na planilha, fica fora da conta.")
st.markdown("- Encomendas, festas, promoções e obras na rua. Some as encomendas à quantidade sugerida.\n- A previsão do tempo: nos testes, conhecer a chuva e a temperatura do dia não reduziu o erro.\n"
            "- A sobra de ontem que ainda pode ser vendida hoje. Desconte antes de produzir.\n- A troca entre itens: quando acaba o croissant, parte dos clientes leva pão doce.\n- Limites de forno, equipe e matéria-prima.\n"
            "- Itens novos, até que tenham pelo menos duas semanas de venda.")

st.subheader("Como usar no dia a dia")
passos([
    ("Exporte as vendas", "Baixe do sistema de caixa as vendas por item e dia. Um ano é o ideal."),
    ("Envie depois de fechar", "A previsão vale para o próximo dia aberto. Quanto mais recente o arquivo, melhor."),
    ("Ajuste o que só você sabe", "Informe o tamanho da assadeira, some encomendas e troque quantidades. A sobra e a falta são refeitas."),
    ("Anote a hora em que cada item acabou", "Coloque na coluna acabou_as. É o que mais melhora a previsão dos dias seguintes."),
])

st.subheader("Palavras usadas")
for t, d in [("Procura", "Quanto os clientes comprariam se nada faltasse. Nos dias sem falta, é igual à venda."), ("Sobra", "Unidades produzidas e não vendidas no dia."), ("Falta", "Unidades que os clientes comprariam, mas que já tinham acabado."),
             ("Chance de bastar", "Em quantos de cada 100 dias parecidos a quantidade produzida atende a todos."), ("Erro por item e dia", "Soma das diferenças entre previsto e ocorrido, dividida pela procura total."), ("Rotisseria", "Setor de pratos prontos, como frango assado, massas e saladas.")]:
    st.markdown(f"**{t}**  \n{d}")
st.write("Quer o detalhe do método, das fontes e da validação?")
st.page_link("paginas/documentacao.py", label="Abrir a documentação técnica", icon=":material/description:")
