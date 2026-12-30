"""Texto único do estudo: alimenta a página do aplicativo, o relatório em Word e PDF e o README."""
from __future__ import annotations

import json
import re
from pathlib import Path

RAIZ = Path(__file__).parents[1]
FIGURAS = Path(__file__).parent / "figuras"
TITULO = "Previsão da procura e definição da produção diária em padarias e rotisserias"
AUTOR, ANO = "César Macieira", "2026"
APP = "https://fornada-de-amanha.streamlit.app"
REPO = "https://github.com/cesarmacieira/producao-padaria"
OBJETIVO = "Relatório técnico do piloto de definição da produção diária em padarias e rotisserias, com o método, os dados, a validação e os resultados."


def _ler(nome: str) -> dict:
    return json.loads((RAIZ / "relatorios" / f"{nome}.json").read_text(encoding="utf-8"))


def n(v: float, casas: int = 0) -> str:
    return f"{v:,.{casas}f}".replace(",", " ").replace(".", ",").replace(" ", ".").replace("-", "−")


av, dados, fa = _ler("avaliacao"), _ler("dados"), _ler("falta")
R, F, S = av["rede"], av["francesa"], av["restaurante"]
BASES = {"rede": "Rede alemã", "francesa": "Padaria francesa", "restaurante": "Restaurante"}
REGRA = {"semana_passada": "semana passada", "media4": "média de 4 semanas", "media4_ritmo": "média de 4 semanas com ritmo"}
mod = lambda a: a["erro"]["modelo_loja_nova"]
reg = lambda a: a["erro"][a["melhor_regra"]]
d5 = lambda a: a["decisao"]["5"]
faixa = lambda x, c=1: f"{n(x[0], c)}% a {n(x[1], c)}%"
fr, frv, pf, h = fa["frescos"]["teste"], fa["frescos"]["validacao"], fa["francesa"], fa["historico"]
mes = lambda t: f"{['jan.', 'fev.', 'mar.', 'abr.', 'maio', 'jun.', 'jul.', 'ago.', 'set.', 'out.', 'nov.', 'dez.'][int(t[5:7]) - 1]} {t[:4]}"
PROPRIA = "elaboração própria."
FONTE = "elaboração própria, com dados de Philippi, Buttler e Stein (2021) e Gimbert (2022)."
FRESCOS = "elaboração própria, com dados de Wang *et al*. (2025)."

RESUMO = (
    "Padarias e rotisserias decidem todo dia quanto produzir de cada item sem saber quanto vão vender. Produzir demais gera descarte, e produzir de menos perde venda. Este trabalho apresenta um piloto que lê as vendas passadas de uma loja e indica a quantidade de cada item para o próximo dia aberto, com a sobra e a falta esperadas. "
    f"Foram usadas três bases públicas: uma rede alemã com 35 lojas, uma padaria francesa e um restaurante de pratos prontos. A previsão é a média de um modelo de árvores de decisão e de uma rede neural, e a rede também fornece a distribuição da procura. Ao receber um arquivo, o modelo ainda se ajusta às vendas daquela loja. No período de teste, em lojas que ficaram fora do treino, o erro por item e dia foi de {n(mod(R), 1)}% na rede, {n(mod(F), 1)}% na padaria francesa e {n(mod(S), 1)}% no restaurante, "
    f"contra {n(reg(R), 1)}%, {n(reg(F), 1)}% e {n(reg(S), 1)}% da melhor regra simples. Com a mesma falta de 5% da procura, a sobra foi {n(d5(R)['corte'])}%, {n(d5(F)['corte'])}% e {n(d5(S)['corte'])}% menor. Nos dias em que um item acaba antes do fechamento, a venda subestima a procura. Uma correção, medida em produtos frescos com falta registrada, reduziu esse erro de {n(fr['sem_correcao']['erro'])}% para {n(fr['com_correcao']['erro'])}%. "
    "O resultado está em um aplicativo aberto, que aceita a planilha da própria loja."
)
PALAVRAS = "padaria; rotisseria; previsão de demanda; produtos perecíveis; desperdício de alimentos."

alternativas = [
    ["Média das 4 semanas, mesmo dia da semana", "21,3", "35,3", "26,0", "Referência"], ["Mesma média, corrigida pelo ritmo de 7 dias", "22,4", "33,2", "28,0", "Referência"], ["Vendas da semana passada", "25,9", "33,3", "32,4", "Referência"],
    ["Árvores de decisão (LightGBM)", "18,0", "23,6", "25,1", "Usado na média"], ["Rede neural densa", "17,8", "23,4", "25,1", "Usada na média"], ["Rede recorrente (GRU)", "17,9", "23,8", "25,2", "Sem ganho"], ["Rede com atenção (*transformer*)", "17,7", "23,3", "25,0", "Ganho pequeno para o peso no aplicativo"],
    ["Modelo pré-treinado (Chronos-2), sem ajuste", "18,8", "24,3", "25,4", "Sem ganho"], ["Média de árvores e rede densa", "17,7", "23,0", "25,0", "Escolhida"]]


def linha(k: str) -> list[str]:
    a = av[k]
    return [BASES[k], n(a["n"]), n(a["media"]), f"{n(mod(a), 1)} ({n(a['erro_ic']['modelo_loja_nova'][0], 1)} a {n(a['erro_ic']['modelo_loja_nova'][1], 1)})", n(a["erro"]["modelo_geral"], 1), n(a["erro"]["modelo_loja_no_treino"], 1)]


SECOES = [
("Introdução", [
    ("p", "Pães, tortas, salgados e pratos prontos valem pouco no dia seguinte. A quantidade a produzir é decidida na véspera ou de madrugada, antes de se conhecer a procura. O que sobra vira descarte ou desconto, e o que falta vira venda perdida e cliente insatisfeito."),
    ("p", "Esse é o problema clássico do jornaleiro: escolher uma quantidade única para um dia de procura incerta, com um custo para cada unidade que sobra e outro para cada unidade que falta. Huber *et al*. (2019) estudaram o problema com dados de uma grande rede de padarias e mostraram que a maior parte do ganho vem de prever melhor a procura."),
    ("p", "Dois obstáculos aparecem na prática. O primeiro é que a loja registra o que vendeu, e não o que venderia se o item não tivesse acabado. O segundo é que uma loja nova não tem equipe nem histórico para treinar um modelo só seu. Este trabalho trata os dois."),
    ("sub", "Objetivos"),
    ("p", "O objetivo geral é apoiar a decisão diária de produção. Os objetivos específicos são:"),
    ("lista", ["prever a procura de cada item no próximo dia aberto, com a incerteza", "transformar a previsão em quantidade a produzir, com a sobra e a falta esperadas", "corrigir a venda dos dias em que o item acabou antes do fechamento", "medir o resultado em lojas e meses que o modelo não viu e comparar com regras simples", "reunir tudo em um aplicativo que aceite a planilha da própria loja"]),
]),
("Dados", [
    ("p", "A {T:bases} resume as três bases de venda. A rede alemã e o restaurante vêm do pacote de Philippi, Buttler e Stein (2021), distribuído sob a licença BSD de três cláusulas. A padaria francesa foi publicada por Gimbert (2022), com direitos reservados aos autores. Seus dados foram usados só para treino e medição e não são redistribuídos."),
    ("tabela", "bases", "Bases de venda usadas no estudo", ["Base", "Lojas", "Itens", "Período", "Unidades vendidas"], [[BASES[k], n(dados[k]["lojas"]), n(dados[k]["itens"]), f"{mes(dados[k]['inicio'])} a {mes(dados[k]['fim'])}", n(dados[k]["unidades"])] for k in BASES], FONTE),
    ("p", "Da padaria francesa saíram os lançamentos que não são produção, como o serviço de fatiar o pão e as bebidas. As devoluções foram descontadas da venda do dia. Um dia sem nenhuma venda foi tratado como loja fechada."),
    ("p", f"Uma quarta base, com {n(fa['frescos']['series'])} séries de produtos frescos em lojas da China (Wang *et al*., 2025), traz a venda e a falta de cada hora. Ela tem só 90 dias e foi usada para medir a correção dos dias com falta. Nela, {n(100 * fa['frescos']['dias_com_falta'])}% dos dias tiveram alguma hora sem produto."),
    ("sub", "Itens avaliados"),
    ("p", "Um item entra na medição de um dia quando, nas quatro semanas anteriores, vendeu pelo menos cinco unidades por dia, em média, e apareceu em 70% dos dias abertos. O critério usa só o passado. No aplicativo, itens de venda menor também recebem previsão."),
]),
("Método", [
    ("p", "A {F:fluxo} resume o caminho, das vendas à ficha de produção."),
    ("figura", "fluxo", "Etapas do estudo", "fluxo.png", PROPRIA),
    ("sub", "Correção dos dias com falta"),
    ("p", "Quando se sabe a hora em que o item acabou, a procura do dia é estimada pela {E:falta}. O resto do dia segue o usual, ajustado pelo ritmo daquele dia."),
    ("eq", "falta", r"\hat{d} = v + r \cdot \frac{v + k\,a}{a + k\,a}"),
    ("p", f"em que *v* é o que foi vendido até acabar, *a* é a venda usual até aquela hora, *r* é a venda usual depois dela e *k* = {n(fa['frescos']['peso'])} segura o ritmo do dia perto do usual. O usual vem de dias sem falta, no mesmo dia da semana, nas oito semanas anteriores. Sem a venda por hora, o aplicativo supõe venda uniforme entre 7 h e 19 h."),
    ("sub", "Entradas do modelo"),
    ("p", "Toda venda é dividida pelo nível recente do item, a média das últimas quatro semanas. Com isso, o mesmo modelo atende itens e lojas de tamanhos diferentes. O Apêndice A lista as entradas. Um teste automático altera as vendas futuras e confere que as entradas não mudam."),
    ("sub", "Modelos de previsão"),
    ("p", "A previsão central é a média de dois modelos treinados com as três bases juntas. O primeiro é o LightGBM (Ke *et al*., 2017), que soma árvores de decisão pequenas e minimiza o erro absoluto. O segundo é uma rede neural densa com blocos residuais, treinada em placa de vídeo, com cinco repetições. "
          "A rede estima 13 quantis da procura, de 5% a 97,5%, com a perda da regressão quantílica (Koenker; Bassett, 1978). Os quantis dão a forma da distribuição em torno da previsão central. No aplicativo, a rede roda sem placa de vídeo."),
    ("sub", "Ajuste à loja"),
    ("p", "O modelo geral não conhece as particularidades de uma loja, como o movimento de verão em uma cidade turística. Por isso, árvores pequenas aprendem, com as vendas da própria loja, o que o modelo geral erra nela. O ajuste é testado nas últimas oito semanas do histórico, que ficam fora desse aprendizado, e recebe um peso de 0 a 1 conforme o que ajudou. "
          "Se não reduziu o erro em cerca de 3%, vale o modelo geral. O ajuste exige pelo menos 200 vendas diárias de itens antes dessas oito semanas e leva poucos segundos no aplicativo."),
    ("sub", "Da previsão à quantidade"),
    ("p", "A quantidade a produzir é o quantil da procura que corresponde à chance desejada de o item bastar para o dia todo. Quem prefere decidir pelo lucro usa a {E:nivel}."),
    ("eq", "nivel", r"\alpha = \frac{p - c}{(p - c) + c}"),
    ("p", "em que *p* é o preço e *c* é o custo da unidade que sobra, sem valor de revenda. A sobra e a falta esperadas são médias sobre a distribuição prevista. A quantidade é arredondada para o lote informado."),
    ("sub", "Separação dos períodos e das lojas"),
    ("p", f"Cada base foi dividida no tempo. As escolhas usaram a validação: janeiro a junho de 2018 na rede, janeiro a março de 2022 na padaria francesa e outubro a dezembro de 2014 no restaurante. O teste veio depois: {mes(R['inicio'])} a {mes(R['fim'])}, {mes(F['inicio'])} a {mes(F['fim'])} e {mes(S['inicio'])} a {mes(S['fim'])}."),
    ("p", "O resultado principal é o de lojas nunca vistas. As 35 lojas da rede foram sorteadas em cinco grupos. Para medir cada grupo, o modelo foi treinado sem ele. Para medir a padaria francesa e o restaurante, cada um ficou inteiro fora do treino. É a situação de quem envia a própria planilha."),
    ("p", "Há uma exceção que precisa ser dita. Antes deste estudo, um teste rápido da ideia olhou uma vez o período de teste da padaria francesa. As escolhas seguintes não usaram esse resultado. As outras duas bases não tinham sido vistas."),
    ("p", "O período de teste foi medido duas vezes neste estudo. A primeira medição, só com o modelo geral, mostrou erro alto na padaria francesa e motivou o ajuste à loja. A forma do ajuste foi escolhida apenas com meses anteriores ao teste, e a segunda medição é a apresentada. A {T:erro} traz também o resultado sem o ajuste."),
    ("sub", "Medidas e regras de comparação"),
    ("p", "O erro é a soma das diferenças absolutas entre previsto e ocorrido, dividida pela procura total, como na {E:erro}. A sobra e a falta também são divididas pela procura total."),
    ("eq", "erro", r"\mathrm{Erro} = \frac{\sum_i |\hat{y}_i - y_i|}{\sum_i y_i}"),
    ("p", "Três regras de loja servem de comparação: repetir a semana passada, usar a média de quatro semanas no mesmo dia da semana e corrigir essa média pelo ritmo dos últimos sete dias. Para virar produção, cada regra recebeu uma margem, por fator ou por reserva proporcional à variação do item. "
          "A comparação da sobra é feita com a mesma falta. A regra e a margem são as melhores no próprio teste, o que favorece as regras. Os intervalos de 95% vêm do sorteio de semanas inteiras, com repetição (Künsch, 1989)."),
]),
("Resultados", [
    ("sub", "Erro da previsão"),
    ("p", f"Em lojas nunca vistas, o modelo errou {n(mod(R), 1)}% na rede, {n(mod(F), 1)}% na padaria francesa e {n(mod(S), 1)}% no restaurante. A {{T:erro}} traz a comparação. Na rede e no restaurante, o modelo geral já basta: ter a loja no treino muda pouco o erro, sinal de que ele aproveita em uma loja o que aprendeu em outras. Na padaria francesa, de movimento muito maior no verão, o ajuste reduziu o erro de {n(F['erro']['modelo_geral'], 1)}% para {n(mod(F), 1)}%."),
    ("tabela", "erro", "Erro do modelo por item e dia no teste, em porcentagem", ["Base", "Previsões", "Média por dia", "Ajustado à loja (intervalo de 95%)", "Geral, sem ajuste", "Com a loja no treino"], [linha(k) for k in BASES], FONTE),
    ("p", "A {T:regras} compara o modelo ajustado com as três regras simples."),
    ("tabela", "regras", "Erro do modelo e das regras simples no teste, em porcentagem", ["Base", "Modelo", "Semana passada", "Média de 4 semanas", "Média com ritmo"], [[BASES[k], n(mod(av[k]), 1), *(n(av[k]["erro"][r], 1) for r in REGRA)] for k in BASES], FONTE),
    ("p", f"No total de unidades da loja por dia, o erro foi de {n(R['erro_loja']['modelo_loja_nova'], 1)}% na rede, {n(F['erro_loja']['modelo_loja_nova'], 1)}% na padaria francesa e {n(S['erro_loja']['modelo_loja_nova'], 1)}% no restaurante. A {{F:meses}} mostra o erro mês a mês."),
    ("figura", "meses", "Erro por item e dia em cada mês do teste", "meses.png", FONTE),
    ("p", "A {T:volume} separa o erro pelo volume de venda. Itens de pouca saída erram mais em porcentagem, porque a venda de um dia para o outro varia ao acaso. Nenhum método elimina essa parte."),
    ("tabela", "volume", "Erro do modelo por volume de venda do item, em porcentagem", ["Unidades por dia", *BASES.values()], [[v, *(n(av[k]["por_volume"][v]["modelo"], 1) if v in av[k]["por_volume"] and av[k]["por_volume"][v]["n"] >= 50 else "–" for k in BASES)] for v in ("até 10", "10 a 20", "20 a 50", "50 a 100", "mais de 100")], FONTE + " Nota: o traço indica menos de 50 previsões."),
    ("sub", "Sobra e falta"),
    ("p", f"A {{T:sobra}} e a {{F:troca}} mostram a decisão. Com 5% de falta, a sobra na rede foi de {n(d5(R)['modelo'], 1)}% com o modelo e de {n(d5(R)['regra'], 1)}% com a melhor regra, uma redução de {n(d5(R)['corte'])}% (intervalo de 95%: {faixa(d5(R)['corte_ic'], 0)}). Na padaria francesa, a redução foi de {n(d5(F)['corte'])}% ({faixa(d5(F)['corte_ic'], 0)}), e no restaurante, de {n(d5(S)['corte'])}% ({faixa(d5(S)['corte_ic'], 0)})."),
    ("tabela", "sobra", "Sobra no teste com a mesma falta, em porcentagem da procura", ["Base", "Falta", "Sobra do modelo", "Sobra da melhor regra", "Redução"], [[BASES[k], n(int(f)), n(v["modelo"], 1), n(v["regra"], 1), n(v["corte"])] for k in BASES for f, v in av[k]["decisao"].items()], FONTE),
    ("figura", "troca", "Sobra e falta no teste, conforme a margem de segurança", "troca.png", FONTE),
    ("p", f"A chance prometida também foi conferida. Com 80% de chance de bastar, a produção atendeu o dia todo em {n(100 * R['nivel80']['bastou'])}% dos casos na rede, {n(100 * F['nivel80']['bastou'])}% na padaria francesa e {n(100 * S['nivel80']['bastou'])}% no restaurante. Na padaria francesa, porém, a falta se concentrou em meses em que o movimento muda depressa: julho, início da alta temporada, respondeu por 40% dela, e maio, por 21%. No total, a falta foi de {n(F['nivel80']['falta'], 1)}% da procura, bem acima dos {n(F['nivel80']['falta_prevista'], 1)}% esperados. A sobra esperada, somada antes de vender, foi de {n(R['nivel80']['sobra_prevista'], 1)}% na rede, e a ocorrida, de {n(R['nivel80']['sobra'], 1)}%."),
    ("sub", "Correção dos dias com falta"),
    ("p", f"O teste da correção pegou {n(fr['n'])} dias completos da base de frescos e cortou cada um em uma hora sorteada entre as horas em que itens de fato acabaram. A {{T:falta}} compara a estimativa com a venda do dia inteiro. Os dias em que um item acaba podem ser mais movimentados que os demais, e essa diferença não é captada pelo teste."),
    ("tabela", "falta", "Erro na procura dos dias com falta, em porcentagem", ["Forma de estimar", "Erro", "Viés"], [["Venda registrada, sem correção", n(fr["sem_correcao"]["erro"], 1), n(fr["sem_correcao"]["vies"], 1)], ["Correção com a hora em que acabou, sem a venda por hora", n(fr["sem_venda_por_hora"]["erro"], 1), n(fr["sem_venda_por_hora"]["vies"], 1)],
        ["Correção com a venda por hora", n(fr["com_correcao"]["erro"], 1), n(fr["com_correcao"]["vies"], 1)]], FRESCOS),
    ("p", f"O efeito na produção foi medido na padaria francesa, com falta simulada: a loja produziria a média de quatro semanas mais 10%, e {n(pf['perdida'])}% da procura ficaria sem atender. Com 80% de chance de bastar, prever sem correção levou a {n(pf['sem_correcao']['falta'], 1)}% de falta e {n(pf['sem_correcao']['sobra'], 1)}% de sobra. "
          f"Com a correção, a falta foi de {n(pf['com_correcao']['falta'], 1)}% e a sobra, de {n(pf['com_correcao']['sobra'], 1)}%, mais perto do caso em que toda a procura é conhecida ({n(pf['venda_completa']['falta'], 1)}% e {n(pf['venda_completa']['sobra'], 1)}%). Essas medidas usam o modelo geral, sem o ajuste à loja."),
    ("sub", "Tamanho do histórico e antecedência"),
    ("p", "A {T:historico} mostra o que acontece com menos histórico ou com a previsão feita mais cedo. As medidas são em lojas nunca vistas, com o modelo geral, sem o ajuste à loja."),
    ("tabela", "historico", "Erro por item e dia conforme o histórico e a antecedência, em porcentagem", ["Situação", *BASES.values()], [[r, *(n(h[k][c], 1) for k in BASES)] for r, c in (("Todo o histórico, na véspera", "completo"), ("1 ano, na véspera", "um_ano"), ("6 meses, na véspera", "seis_meses"), ("8 semanas, na véspera", "oito_semanas"), ("5 semanas, na véspera", "cinco_semanas"), ("Todo o histórico, 2 dias antes", "antes_2"), ("Todo o histórico, 3 dias antes", "antes_3"), ("Todo o histórico, 7 dias antes", "antes_7"))],
        FONTE + " Nota: na rede alemã, foi usado um de cada três dias do teste."),
    ("sub", "Alternativas testadas"),
    ("p", "A {T:tentativas} reúne o que foi comparado na validação, com as lojas no treino. Métodos muito diferentes chegaram quase ao mesmo erro, o que indica que o restante é, em grande parte, variação do próprio dia. O Chronos-2 é um modelo pronto de séries temporais (Ansari *et al*., 2025), usado sem ajuste."),
    ("tabela", "tentativas", "Alternativas testadas na validação: erro por item e dia, em porcentagem", ["Alternativa", *BASES.values(), "Decisão"], alternativas, FONTE + " Nota: diferenças de poucos décimos não são conclusivas."),
    ("p", "Também foram testados, sem ganho útil:"),
    ("lista", ["informar a chuva e a temperatura do próprio dia: mesmo com os valores observados, o erro não caiu", "treinar um modelo só para cada base: foi pior na padaria francesa e no restaurante, que têm menos dados", "deduzir pela hora da última venda que o item acabou: um em cada três avisos era falso, e por isso o aplicativo pede essa informação"]),
]),
("Limitações", [
    ("lista", ["as bases são europeias, de 2013 a 2022, e nenhuma é de loja brasileira", "duas das três bases têm uma loja só, e a rede alemã traz apenas três produtos por loja", "a base do restaurante registra ingredientes principais, e não pratos prontos de balcão",
               "as bases de padaria não informam quando os itens acabaram, e parte da venda usada como procura pode estar subestimada", "a comparação da sobra supõe que tudo é produzido antes de abrir; quem assa várias vezes ao dia já tem parte desse ganho",
               "encomendas, promoções, preço, troca entre itens e limites de forno e equipe não entram na conta", "em feriados o erro é maior, porque há poucos exemplos", "em mudanças rápidas de movimento, como o início da alta temporada em cidade turística, a falta passa do esperado", "o exemplo de padaria e rotisseria do aplicativo é simulado, inclusive preços e custos, e não serve de prova de ganho"]),
    ("p", "O próximo passo é acompanhar uma loja por algumas semanas, com a produção, a sobra e a hora em que cada item acaba anotadas todo dia. Assim o ganho pode ser medido de verdade."),
]),
("Como reproduzir", [
    ("p", f"O código está em repositório público, no endereço {REPO}. É preciso ter Python 3.12. Para abrir o aplicativo com o modelo já treinado, use:"),
    ("codigo", "pip install -r requirements.txt\nstreamlit run app.py"),
    ("p", "Para refazer o estudo, instale também `requirements-treino.txt` e siga o {Q:etapas}. A placa de vídeo acelera o treino da rede, mas não é obrigatória. A base da padaria francesa exige uma conta gratuita no Kaggle."),
    ("quadro", "etapas", "Etapas para refazer o estudo", ["Etapa", "Comando", "O que faz"], [
        ["1", "`python 01_obter_dados.py`", "Baixa as bases públicas"], ["2", "`python 02_preparar_dados.py`", "Deixa as bases no mesmo formato"], ["3a", "`python 03a_tabela.py`", "Monta as entradas de cada dia"],
        ["3b", "`python 03_treinar.py teste`", "Treina o modelo; repetir com os grupos 0 a 6 e com `app`"], ["4", "`python 04_avaliar.py`", "Ajusta o modelo a cada loja e mede o erro, a sobra e a falta"], ["5", "`python 05_avaliar_falta.py`", "Mede a correção da falta e o efeito do histórico"],
        ["6", "`python 06_preparar_app.py`", "Gera os arquivos de exemplo"], ["7", "`python 07_gerar_relatorio.py`", "Monta as figuras, este relatório e o README"]], PROPRIA),
    ("p", "Os testes automáticos rodam com `python -m pytest tests`. O Apêndice B descreve os arquivos usados pelo aplicativo."),
]),
("Considerações finais", [
    ("p", f"O piloto mostra que as vendas passadas bastam para decidir melhor a produção do dia seguinte. Em lojas que o modelo nunca viu, com a mesma falta, a sobra foi de {n(min(d5(a)['corte'] for a in av.values()))}% a {n(max(d5(a)['corte'] for a in av.values()))}% menor que a da melhor regra simples. O ganho foi maior nas padarias do que no restaurante, onde a média de quatro semanas já funciona bem."),
    ("p", "Como o ganho muda de loja para loja, o aplicativo refaz a comparação com os dados de quem o usa, mostra a sobra e a falta de cada escolha e deixa a decisão com quem conhece o balcão."),
]),
]

ACESSO = "Acesso em: 30 dez. 2026."
REFERENCIAS = [
    f"ANSARI, A. F. *et al*. Chronos-2: from univariate to universal forecasting. **arXiv**, 2025. Disponível em: https://arxiv.org/abs/2510.15821. {ACESSO}",
    "ASSOCIAÇÃO BRASILEIRA DE NORMAS TÉCNICAS. **ABNT NBR 10719**: informação e documentação: relatório técnico e/ou científico: apresentação. Rio de Janeiro: ABNT, 2025.",
    f"GIMBERT, M. **French bakery daily sales**. [S. l.]: Kaggle, 2022. Conjunto de dados. Disponível em: https://www.kaggle.com/datasets/matthieugimbert/french-bakery-daily-sales. {ACESSO}",
    "HUBER, J. *et al*. A data-driven newsvendor problem: from data to decision. **European Journal of Operational Research**, v. 278, n. 3, p. 904-915, 2019. DOI: https://doi.org/10.1016/j.ejor.2019.04.043.",
    f"KE, G. *et al*. LightGBM: a highly efficient gradient boosting decision tree. **Advances in Neural Information Processing Systems**, v. 30, 2017. Disponível em: https://proceedings.neurips.cc/paper/2017/hash/6449f44a102fde848669bdd9eb6b76fa-Abstract.html. {ACESSO}",
    "KOENKER, R.; BASSETT, G. Regression quantiles. **Econometrica**, v. 46, n. 1, p. 33-50, 1978. DOI: https://doi.org/10.2307/1913643.",
    "KÜNSCH, H. R. The jackknife and the bootstrap for general stationary observations. **The Annals of Statistics**, v. 17, n. 3, p. 1217-1241, 1989. DOI: https://doi.org/10.1214/aos/1176347265.",
    "PHILIPPI, A.; BUTTLER, S.; STEIN, N. ddop: a python package for data-driven operations management. **Journal of Open Source Software**, v. 6, n. 66, 3429, 2021. DOI: https://doi.org/10.21105/joss.03429.",
    f"WANG, Y. *et al*. FreshRetailNet-50K: a stockout-annotated censored demand dataset for latent demand recovery and forecasting in fresh retail. **arXiv**, 2025. Disponível em: https://arxiv.org/abs/2505.16319. {ACESSO}",
]
SIGLAS = [("BSD", "Berkeley Software Distribution, família de licenças de código aberto"), ("CSV", "Arquivo de texto com valores separados (comma-separated values)"), ("GRU", "Rede neural recorrente com portas (gated recurrent unit)")]

APENDICES = [
("Entradas do modelo", [
    ("p", "O {Q:entradas} agrupa as entradas. Todas são conhecidas na véspera. As vendas estão divididas pelo nível recente do item ou da loja."),
    ("quadro", "entradas", "Entradas do modelo, por grupo", ["Grupo", "O que contém"], [
        ["Mesmo dia da semana", "Vendas das últimas oito semanas, uma a uma, com média, mediana, média com mais peso no recente e desvio"], ["Dias recentes", "Vendas dos últimos sete dias, uma a uma, e médias de 7, 56 e 91 dias"],
        ["Ritmo", "Venda dos últimos 2, 3, 7 e 14 dias em relação ao usual de cada dia da semana"], ["Movimento da loja", "As mesmas medidas para o total da loja, e a parte do item nesse total"],
        ["Ano anterior", "Quanto a venda mudou, um ano antes, na semana e na quinzena seguintes"], ["Calendário", "Dia da semana, dia do mês, época do ano, férias escolares, feriado na véspera, no dia e nos dois dias seguintes"],
        ["Feriados passados", "Venda média do item e da loja em feriados anteriores"], ["Funcionamento", "Se a loja abriu na véspera e se abre no dia seguinte"], ["Tamanho e regularidade", "Nível de venda do item e da loja, variação e parte dos dias sem venda"]], PROPRIA)]),
("Arquivos usados pelo aplicativo", [
    ("p", "O aplicativo lê os arquivos do {Q:arquivos}. O arquivo que o visitante envia é usado só durante a visita e não é gravado."),
    ("quadro", "arquivos", "Arquivos do aplicativo", ["Arquivo", "Conteúdo"], [
        ["`modelos/app/`", "Árvores de decisão e pesos da rede neural, treinados com as três bases, menos a loja real usada como exemplo"], ["`dados_app/exemplo_padaria_rotisseria.*`", "Exemplo simulado, com venda por item e dia, preço, custo e hora em que o item acabou"],
        ["`dados_app/exemplo_venda_por_hora.csv`", "A mesma loja simulada, com a venda de cada hora"], ["`dados_app/exemplo_loja_real_alemanha.csv`", "Vendas reais de três produtos de uma loja da rede alemã"], ["`relatorios/*.json`", "Medidas de erro, sobra, falta e base"]], PROPRIA)]),
]


def _numerar() -> dict[str, int]:
    """Número de cada tabela, quadro, figura e equação, na ordem em que aparecem."""
    conta, saida = {}, {}
    for _, blocos in SECOES + APENDICES:
        for b in blocos:
            if b[0] in ("tabela", "quadro", "figura", "eq"):
                letra = {"tabela": "T", "quadro": "Q", "figura": "F", "eq": "E"}[b[0]]
                conta[letra] = conta.get(letra, 0) + 1
                assert f"{letra}:{b[1]}" not in saida, b[1]
                saida[f"{letra}:{b[1]}"] = conta[letra]
    return saida


NUMERO = _numerar()
NOME = {"T": "Tabela", "Q": "Quadro", "F": "Figura"}


def texto(t: str) -> str:
    """Troca as chamadas {T:chave} pelo nome numerado."""
    f = lambda m: f"Equação ({NUMERO[m[0][1:-1]]})" if m[1] == "E" else f"{NOME[m[1]]} {NUMERO[m[0][1:-1]]}"
    return re.sub(r"\{([TQFE]):\w+\}", f, t)
