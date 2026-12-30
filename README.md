# Previsão da procura e definição da produção diária em padarias e rotisserias

César Macieira, 2026

**Aplicativo:** https://fornada-de-amanha.streamlit.app  
**Relatório técnico:** [PDF](documentacao/relatorio_tecnico.pdf) e [Word](documentacao/relatorio_tecnico.docx)

## Resumo

Padarias e rotisserias decidem todo dia quanto produzir de cada item sem saber quanto vão vender. Produzir demais gera descarte, e produzir de menos perde venda. Este trabalho apresenta um piloto que lê as vendas passadas de uma loja e indica a quantidade de cada item para o próximo dia aberto, com a sobra e a falta esperadas. Foram usadas três bases públicas: uma rede alemã com 35 lojas, uma padaria francesa e um restaurante de pratos prontos. A previsão é a média de um modelo de árvores de decisão e de uma rede neural, e a rede também fornece a distribuição da procura. Ao receber um arquivo, o modelo ainda se ajusta às vendas daquela loja. No período de teste, em lojas que ficaram fora do treino, o erro por item e dia foi de 18,1% na rede, 22,9% na padaria francesa e 24,5% no restaurante, contra 20,8%, 32,6% e 26,9% da melhor regra simples. Com a mesma falta de 5% da procura, a sobra foi 26%, 53% e 14% menor. Nos dias em que um item acaba antes do fechamento, a venda subestima a procura. Uma correção, medida em produtos frescos com falta registrada, reduziu esse erro de 33% para 16%. O resultado está em um aplicativo aberto, que aceita a planilha da própria loja.

**Palavras-chave:** padaria; rotisseria; previsão de demanda; produtos perecíveis; desperdício de alimentos.

## Sumário

1. Introdução
2. Dados
3. Método
4. Resultados
5. Limitações
6. Como reproduzir
7. Considerações finais

Referências, Apêndice A e Apêndice B e Licenças

## 1 Introdução

Pães, tortas, salgados e pratos prontos valem pouco no dia seguinte. A quantidade a produzir é decidida na véspera ou de madrugada, antes de se conhecer a procura. O que sobra vira descarte ou desconto, e o que falta vira venda perdida e cliente insatisfeito.

Esse é o problema clássico do jornaleiro: escolher uma quantidade única para um dia de procura incerta, com um custo para cada unidade que sobra e outro para cada unidade que falta. Huber *et al*. (2019) estudaram o problema com dados de uma grande rede de padarias e mostraram que a maior parte do ganho vem de prever melhor a procura.

Dois obstáculos aparecem na prática. O primeiro é que a loja registra o que vendeu, e não o que venderia se o item não tivesse acabado. O segundo é que uma loja nova não tem equipe nem histórico para treinar um modelo só seu. Este trabalho trata os dois.

### 1.1 Objetivos

O objetivo geral é apoiar a decisão diária de produção. Os objetivos específicos são:

- a) prever a procura de cada item no próximo dia aberto, com a incerteza;
- b) transformar a previsão em quantidade a produzir, com a sobra e a falta esperadas;
- c) corrigir a venda dos dias em que o item acabou antes do fechamento;
- d) medir o resultado em lojas e meses que o modelo não viu e comparar com regras simples;
- e) reunir tudo em um aplicativo que aceite a planilha da própria loja.

## 2 Dados

A Tabela 1 resume as três bases de venda. A rede alemã e o restaurante vêm do pacote de Philippi, Buttler e Stein (2021), distribuído sob a licença BSD de três cláusulas. A padaria francesa foi publicada por Gimbert (2022), com direitos reservados aos autores. Seus dados foram usados só para treino e medição e não são redistribuídos.

**Tabela 1 – Bases de venda usadas no estudo**

| Base | Lojas | Itens | Período | Unidades vendidas |
| --- | --- | --- | --- | --- |
| Rede alemã | 35 | 3 | jan. 2016 a abr. 2019 | 12.761.774 |
| Padaria francesa | 1 | 126 | jan. 2021 a set. 2022 | 321.879 |
| Restaurante | 1 | 7 | out. 2013 a nov. 2015 | 95.429 |

Fonte: elaboração própria, com dados de Philippi, Buttler e Stein (2021) e Gimbert (2022).

Da padaria francesa saíram os lançamentos que não são produção, como o serviço de fatiar o pão e as bebidas. As devoluções foram descontadas da venda do dia. Um dia sem nenhuma venda foi tratado como loja fechada.

Uma quarta base, com 50.000 séries de produtos frescos em lojas da China (Wang *et al*., 2025), traz a venda e a falta de cada hora. Ela tem só 90 dias e foi usada para medir a correção dos dias com falta. Nela, 44% dos dias tiveram alguma hora sem produto.

### 2.1 Itens avaliados

Um item entra na medição de um dia quando, nas quatro semanas anteriores, vendeu pelo menos cinco unidades por dia, em média, e apareceu em 70% dos dias abertos. O critério usa só o passado. No aplicativo, itens de venda menor também recebem previsão.

## 3 Método

A Figura 1 resume o caminho, das vendas à ficha de produção.

**Figura 1 – Etapas do estudo**

![Etapas do estudo](documentacao/figuras/fluxo.png)

Fonte: elaboração própria.

### 3.1 Correção dos dias com falta

Quando se sabe a hora em que o item acabou, a procura do dia é estimada pela Equação (1). O resto do dia segue o usual, ajustado pelo ritmo daquele dia.

$$ \hat{d} = v + r \cdot \frac{v + k\,a}{a + k\,a} \qquad (1) $$

em que *v* é o que foi vendido até acabar, *a* é a venda usual até aquela hora, *r* é a venda usual depois dela e *k* = 4 segura o ritmo do dia perto do usual. O usual vem de dias sem falta, no mesmo dia da semana, nas oito semanas anteriores. Sem a venda por hora, o aplicativo supõe venda uniforme entre 7 h e 19 h.

### 3.2 Entradas do modelo

Toda venda é dividida pelo nível recente do item, a média das últimas quatro semanas. Com isso, o mesmo modelo atende itens e lojas de tamanhos diferentes. O Apêndice A lista as entradas. Um teste automático altera as vendas futuras e confere que as entradas não mudam.

### 3.3 Modelos de previsão

A previsão central é a média de dois modelos treinados com as três bases juntas. O primeiro é o LightGBM (Ke *et al*., 2017), que soma árvores de decisão pequenas e minimiza o erro absoluto. O segundo é uma rede neural densa com blocos residuais, treinada em placa de vídeo, com cinco repetições. A rede estima 13 quantis da procura, de 5% a 97,5%, com a perda da regressão quantílica (Koenker; Bassett, 1978). Os quantis dão a forma da distribuição em torno da previsão central. No aplicativo, a rede roda sem placa de vídeo.

### 3.4 Ajuste à loja

O modelo geral não conhece as particularidades de uma loja, como o movimento de verão em uma cidade turística. Por isso, árvores pequenas aprendem, com as vendas da própria loja, o que o modelo geral erra nela. O ajuste é testado nas últimas oito semanas do histórico, que ficam fora desse aprendizado, e recebe um peso de 0 a 1 conforme o que ajudou. Se não reduziu o erro em cerca de 3%, vale o modelo geral. O ajuste exige pelo menos 200 vendas diárias de itens antes dessas oito semanas e leva poucos segundos no aplicativo.

### 3.5 Da previsão à quantidade

A quantidade a produzir é o quantil da procura que corresponde à chance desejada de o item bastar para o dia todo. Quem prefere decidir pelo lucro usa a Equação (2).

$$ \alpha = \frac{p - c}{(p - c) + c} \qquad (2) $$

em que *p* é o preço e *c* é o custo da unidade que sobra, sem valor de revenda. A sobra e a falta esperadas são médias sobre a distribuição prevista. A quantidade é arredondada para o lote informado.

### 3.6 Separação dos períodos e das lojas

Cada base foi dividida no tempo. As escolhas usaram a validação: janeiro a junho de 2018 na rede, janeiro a março de 2022 na padaria francesa e outubro a dezembro de 2014 no restaurante. O teste veio depois: jul. 2018 a abr. 2019, abr. 2022 a set. 2022 e jan. 2015 a nov. 2015.

O resultado principal é o de lojas nunca vistas. As 35 lojas da rede foram sorteadas em cinco grupos. Para medir cada grupo, o modelo foi treinado sem ele. Para medir a padaria francesa e o restaurante, cada um ficou inteiro fora do treino. É a situação de quem envia a própria planilha.

Há uma exceção que precisa ser dita. Antes deste estudo, um teste rápido da ideia olhou uma vez o período de teste da padaria francesa. As escolhas seguintes não usaram esse resultado. As outras duas bases não tinham sido vistas.

O período de teste foi medido duas vezes neste estudo. A primeira medição, só com o modelo geral, mostrou erro alto na padaria francesa e motivou o ajuste à loja. A forma do ajuste foi escolhida apenas com meses anteriores ao teste, e a segunda medição é a apresentada. A Tabela 2 traz também o resultado sem o ajuste.

### 3.7 Medidas e regras de comparação

O erro é a soma das diferenças absolutas entre previsto e ocorrido, dividida pela procura total, como na Equação (3). A sobra e a falta também são divididas pela procura total.

$$ \mathrm{Erro} = \frac{\sum_i |\hat{y}_i - y_i|}{\sum_i y_i} \qquad (3) $$

Três regras de loja servem de comparação: repetir a semana passada, usar a média de quatro semanas no mesmo dia da semana e corrigir essa média pelo ritmo dos últimos sete dias. Para virar produção, cada regra recebeu uma margem, por fator ou por reserva proporcional à variação do item. A comparação da sobra é feita com a mesma falta. A regra e a margem são as melhores no próprio teste, o que favorece as regras. Os intervalos de 95% vêm do sorteio de semanas inteiras, com repetição (Künsch, 1989).

## 4 Resultados

### 4.1 Erro da previsão

Em lojas nunca vistas, o modelo errou 18,1% na rede, 22,9% na padaria francesa e 24,5% no restaurante. A Tabela 2 traz a comparação. Na rede e no restaurante, o modelo geral já basta: ter a loja no treino muda pouco o erro, sinal de que ele aproveita em uma loja o que aprendeu em outras. Na padaria francesa, de movimento muito maior no verão, o ajuste reduziu o erro de 26,7% para 22,9%.

**Tabela 2 – Erro do modelo por item e dia no teste, em porcentagem**

| Base | Previsões | Média por dia | Ajustado à loja (intervalo de 95%) | Geral, sem ajuste | Com a loja no treino |
| --- | --- | --- | --- | --- | --- |
| Rede alemã | 28.845 | 94 | 18,1 (17,6 a 18,7) | 18,2 | 17,9 |
| Padaria francesa | 3.449 | 28 | 22,9 (20,1 a 26,1) | 26,7 | 21,1 |
| Restaurante | 1.607 | 23 | 24,5 (23,0 a 26,0) | 24,5 | 24,3 |

Fonte: elaboração própria, com dados de Philippi, Buttler e Stein (2021) e Gimbert (2022).

A Tabela 3 compara o modelo ajustado com as três regras simples.

**Tabela 3 – Erro do modelo e das regras simples no teste, em porcentagem**

| Base | Modelo | Semana passada | Média de 4 semanas | Média com ritmo |
| --- | --- | --- | --- | --- |
| Rede alemã | 18,1 | 24,4 | 20,8 | 21,7 |
| Padaria francesa | 22,9 | 34,1 | 37,7 | 32,6 |
| Restaurante | 24,5 | 33,1 | 26,9 | 28,4 |

Fonte: elaboração própria, com dados de Philippi, Buttler e Stein (2021) e Gimbert (2022).

No total de unidades da loja por dia, o erro foi de 14,0% na rede, 15,6% na padaria francesa e 15,4% no restaurante. A Figura 2 mostra o erro mês a mês.

**Figura 2 – Erro por item e dia em cada mês do teste**

![Erro por item e dia em cada mês do teste](documentacao/figuras/meses.png)

Fonte: elaboração própria, com dados de Philippi, Buttler e Stein (2021) e Gimbert (2022).

A Tabela 4 separa o erro pelo volume de venda. Itens de pouca saída erram mais em porcentagem, porque a venda de um dia para o outro varia ao acaso. Nenhum método elimina essa parte.

**Tabela 4 – Erro do modelo por volume de venda do item, em porcentagem**

| Unidades por dia | Rede alemã | Padaria francesa | Restaurante |
| --- | --- | --- | --- |
| até 10 | 37,2 | 34,3 | 34,8 |
| 10 a 20 | 30,8 | 26,4 | 29,3 |
| 20 a 50 | 22,0 | 26,6 | 22,8 |
| 50 a 100 | 19,6 | 20,9 | – |
| mais de 100 | 16,5 | 17,8 | – |

Fonte: elaboração própria, com dados de Philippi, Buttler e Stein (2021) e Gimbert (2022). Nota: o traço indica menos de 50 previsões.

### 4.2 Sobra e falta

A Tabela 5 e a Figura 3 mostram a decisão. Com 5% de falta, a sobra na rede foi de 16,0% com o modelo e de 21,6% com a melhor regra, uma redução de 26% (intervalo de 95%: 21% a 32%). Na padaria francesa, a redução foi de 53% (35% a 67%), e no restaurante, de 14% (9% a 18%).

**Tabela 5 – Sobra no teste com a mesma falta, em porcentagem da procura**

| Base | Falta | Sobra do modelo | Sobra da melhor regra | Redução |
| --- | --- | --- | --- | --- |
| Rede alemã | 3 | 23,1 | 32,5 | 29 |
| Rede alemã | 5 | 16,0 | 21,6 | 26 |
| Rede alemã | 8 | 10,4 | 13,9 | 25 |
| Rede alemã | 12 | 6,3 | 8,6 | 27 |
| Padaria francesa | 3 | 35,3 | 81,9 | 57 |
| Padaria francesa | 5 | 24,8 | 53,1 | 53 |
| Padaria francesa | 8 | 16,3 | 31,9 | 49 |
| Padaria francesa | 12 | 10,2 | 21,5 | 53 |
| Restaurante | 3 | 34,4 | 39,6 | 13 |
| Restaurante | 5 | 25,5 | 29,6 | 14 |
| Restaurante | 8 | 18,1 | 21,4 | 16 |
| Restaurante | 12 | 12,5 | 15,0 | 17 |

Fonte: elaboração própria, com dados de Philippi, Buttler e Stein (2021) e Gimbert (2022).

**Figura 3 – Sobra e falta no teste, conforme a margem de segurança**

![Sobra e falta no teste, conforme a margem de segurança](documentacao/figuras/troca.png)

Fonte: elaboração própria, com dados de Philippi, Buttler e Stein (2021) e Gimbert (2022).

A chance prometida também foi conferida. Com 80% de chance de bastar, a produção atendeu o dia todo em 81% dos casos na rede, 75% na padaria francesa e 84% no restaurante. Na padaria francesa, porém, a falta se concentrou em meses em que o movimento muda depressa: julho, início da alta temporada, respondeu por 40% dela, e maio, por 21%. No total, a falta foi de 7,8% da procura, bem acima dos 3,1% esperados. A sobra esperada, somada antes de vender, foi de 22,1% na rede, e a ocorrida, de 20,9%.

### 4.3 Correção dos dias com falta

O teste da correção pegou 124.000 dias completos da base de frescos e cortou cada um em uma hora sorteada entre as horas em que itens de fato acabaram. A Tabela 6 compara a estimativa com a venda do dia inteiro. Os dias em que um item acaba podem ser mais movimentados que os demais, e essa diferença não é captada pelo teste.

**Tabela 6 – Erro na procura dos dias com falta, em porcentagem**

| Forma de estimar | Erro | Viés |
| --- | --- | --- |
| Venda registrada, sem correção | 33,0 | −33,0 |
| Correção com a hora em que acabou, sem a venda por hora | 19,0 | 6,5 |
| Correção com a venda por hora | 16,0 | −0,3 |

Fonte: elaboração própria, com dados de Wang *et al*. (2025).

O efeito na produção foi medido na padaria francesa, com falta simulada: a loja produziria a média de quatro semanas mais 10%, e 15% da procura ficaria sem atender. Com 80% de chance de bastar, prever sem correção levou a 15,7% de falta e 14,1% de sobra. Com a correção, a falta foi de 11,1% e a sobra, de 17,6%, mais perto do caso em que toda a procura é conhecida (8,3% e 20,7%). Essas medidas usam o modelo geral, sem o ajuste à loja.

### 4.4 Tamanho do histórico e antecedência

A Tabela 7 mostra o que acontece com menos histórico ou com a previsão feita mais cedo. As medidas são em lojas nunca vistas, com o modelo geral, sem o ajuste à loja.

**Tabela 7 – Erro por item e dia conforme o histórico e a antecedência, em porcentagem**

| Situação | Rede alemã | Padaria francesa | Restaurante |
| --- | --- | --- | --- |
| Todo o histórico, na véspera | 18,3 | 26,7 | 24,5 |
| 1 ano, na véspera | 18,8 | 28,2 | 24,7 |
| 6 meses, na véspera | 18,4 | 29,2 | 24,5 |
| 8 semanas, na véspera | 18,4 | 29,4 | 24,6 |
| 5 semanas, na véspera | 18,7 | 29,2 | 25,0 |
| Todo o histórico, 2 dias antes | 18,5 | 28,0 | 24,7 |
| Todo o histórico, 3 dias antes | 18,8 | 29,6 | 24,8 |
| Todo o histórico, 7 dias antes | 22,5 | 31,4 | 27,0 |

Fonte: elaboração própria, com dados de Philippi, Buttler e Stein (2021) e Gimbert (2022). Nota: na rede alemã, foi usado um de cada três dias do teste.

### 4.5 Alternativas testadas

A Tabela 8 reúne o que foi comparado na validação, com as lojas no treino. Métodos muito diferentes chegaram quase ao mesmo erro, o que indica que o restante é, em grande parte, variação do próprio dia. O Chronos-2 é um modelo pronto de séries temporais (Ansari *et al*., 2025), usado sem ajuste.

**Tabela 8 – Alternativas testadas na validação: erro por item e dia, em porcentagem**

| Alternativa | Rede alemã | Padaria francesa | Restaurante | Decisão |
| --- | --- | --- | --- | --- |
| Média das 4 semanas, mesmo dia da semana | 21,3 | 35,3 | 26,0 | Referência |
| Mesma média, corrigida pelo ritmo de 7 dias | 22,4 | 33,2 | 28,0 | Referência |
| Vendas da semana passada | 25,9 | 33,3 | 32,4 | Referência |
| Árvores de decisão (LightGBM) | 18,0 | 23,6 | 25,1 | Usado na média |
| Rede neural densa | 17,8 | 23,4 | 25,1 | Usada na média |
| Rede recorrente (GRU) | 17,9 | 23,8 | 25,2 | Sem ganho |
| Rede com atenção (*transformer*) | 17,7 | 23,3 | 25,0 | Ganho pequeno para o peso no aplicativo |
| Modelo pré-treinado (Chronos-2), sem ajuste | 18,8 | 24,3 | 25,4 | Sem ganho |
| Média de árvores e rede densa | 17,7 | 23,0 | 25,0 | Escolhida |

Fonte: elaboração própria, com dados de Philippi, Buttler e Stein (2021) e Gimbert (2022). Nota: diferenças de poucos décimos não são conclusivas.

Também foram testados, sem ganho útil:

- a) informar a chuva e a temperatura do próprio dia: mesmo com os valores observados, o erro não caiu;
- b) treinar um modelo só para cada base: foi pior na padaria francesa e no restaurante, que têm menos dados;
- c) deduzir pela hora da última venda que o item acabou: um em cada três avisos era falso, e por isso o aplicativo pede essa informação.

## 5 Limitações

- a) as bases são europeias, de 2013 a 2022, e nenhuma é de loja brasileira;
- b) duas das três bases têm uma loja só, e a rede alemã traz apenas três produtos por loja;
- c) a base do restaurante registra ingredientes principais, e não pratos prontos de balcão;
- d) as bases de padaria não informam quando os itens acabaram, e parte da venda usada como procura pode estar subestimada;
- e) a comparação da sobra supõe que tudo é produzido antes de abrir; quem assa várias vezes ao dia já tem parte desse ganho;
- f) encomendas, promoções, preço, troca entre itens e limites de forno e equipe não entram na conta;
- g) em feriados o erro é maior, porque há poucos exemplos;
- h) em mudanças rápidas de movimento, como o início da alta temporada em cidade turística, a falta passa do esperado;
- i) o exemplo de padaria e rotisseria do aplicativo é simulado, inclusive preços e custos, e não serve de prova de ganho.

O próximo passo é acompanhar uma loja por algumas semanas, com a produção, a sobra e a hora em que cada item acaba anotadas todo dia. Assim o ganho pode ser medido de verdade.

## 6 Como reproduzir

O código está em repositório público, no endereço https://github.com/cesarmacieira/producao-padaria. É preciso ter Python 3.12. Para abrir o aplicativo com o modelo já treinado, use:

```powershell
pip install -r requirements.txt
streamlit run app.py
```

Para refazer o estudo, instale também `requirements-treino.txt` e siga o Quadro 1. A placa de vídeo acelera o treino da rede, mas não é obrigatória. A base da padaria francesa exige uma conta gratuita no Kaggle.

**Quadro 1 – Etapas para refazer o estudo**

| Etapa | Comando | O que faz |
| --- | --- | --- |
| 1 | `python 01_obter_dados.py` | Baixa as bases públicas |
| 2 | `python 02_preparar_dados.py` | Deixa as bases no mesmo formato |
| 3a | `python 03a_tabela.py` | Monta as entradas de cada dia |
| 3b | `python 03_treinar.py teste` | Treina o modelo; repetir com os grupos 0 a 6 e com `app` |
| 4 | `python 04_avaliar.py` | Ajusta o modelo a cada loja e mede o erro, a sobra e a falta |
| 5 | `python 05_avaliar_falta.py` | Mede a correção da falta e o efeito do histórico |
| 6 | `python 06_preparar_app.py` | Gera os arquivos de exemplo |
| 7 | `python 07_gerar_relatorio.py` | Monta as figuras, este relatório e o README |

Fonte: elaboração própria.

Os testes automáticos rodam com `python -m pytest tests`. O Apêndice B descreve os arquivos usados pelo aplicativo.

## 7 Considerações finais

O piloto mostra que as vendas passadas bastam para decidir melhor a produção do dia seguinte. Em lojas que o modelo nunca viu, com a mesma falta, a sobra foi de 14% a 53% menor que a da melhor regra simples. O ganho foi maior nas padarias do que no restaurante, onde a média de quatro semanas já funciona bem.

Como o ganho muda de loja para loja, o aplicativo refaz a comparação com os dados de quem o usa, mostra a sobra e a falta de cada escolha e deixa a decisão com quem conhece o balcão.

## Referências

ANSARI, A. F. *et al*. Chronos-2: from univariate to universal forecasting. **arXiv**, 2025. Disponível em: https://arxiv.org/abs/2510.15821. Acesso em: 30 dez. 2026.

ASSOCIAÇÃO BRASILEIRA DE NORMAS TÉCNICAS. **ABNT NBR 10719**: informação e documentação: relatório técnico e/ou científico: apresentação. Rio de Janeiro: ABNT, 2025.

GIMBERT, M. **French bakery daily sales**. [S. l.]: Kaggle, 2022. Conjunto de dados. Disponível em: https://www.kaggle.com/datasets/matthieugimbert/french-bakery-daily-sales. Acesso em: 30 dez. 2026.

HUBER, J. *et al*. A data-driven newsvendor problem: from data to decision. **European Journal of Operational Research**, v. 278, n. 3, p. 904-915, 2019. DOI: https://doi.org/10.1016/j.ejor.2019.04.043.

KE, G. *et al*. LightGBM: a highly efficient gradient boosting decision tree. **Advances in Neural Information Processing Systems**, v. 30, 2017. Disponível em: https://proceedings.neurips.cc/paper/2017/hash/6449f44a102fde848669bdd9eb6b76fa-Abstract.html. Acesso em: 30 dez. 2026.

KOENKER, R.; BASSETT, G. Regression quantiles. **Econometrica**, v. 46, n. 1, p. 33-50, 1978. DOI: https://doi.org/10.2307/1913643.

KÜNSCH, H. R. The jackknife and the bootstrap for general stationary observations. **The Annals of Statistics**, v. 17, n. 3, p. 1217-1241, 1989. DOI: https://doi.org/10.1214/aos/1176347265.

PHILIPPI, A.; BUTTLER, S.; STEIN, N. ddop: a python package for data-driven operations management. **Journal of Open Source Software**, v. 6, n. 66, 3429, 2021. DOI: https://doi.org/10.21105/joss.03429.

WANG, Y. *et al*. FreshRetailNet-50K: a stockout-annotated censored demand dataset for latent demand recovery and forecasting in fresh retail. **arXiv**, 2025. Disponível em: https://arxiv.org/abs/2505.16319. Acesso em: 30 dez. 2026.

## Apêndice A – Entradas do modelo

O Quadro 2 agrupa as entradas. Todas são conhecidas na véspera. As vendas estão divididas pelo nível recente do item ou da loja.

**Quadro 2 – Entradas do modelo, por grupo**

| Grupo | O que contém |
| --- | --- |
| Mesmo dia da semana | Vendas das últimas oito semanas, uma a uma, com média, mediana, média com mais peso no recente e desvio |
| Dias recentes | Vendas dos últimos sete dias, uma a uma, e médias de 7, 56 e 91 dias |
| Ritmo | Venda dos últimos 2, 3, 7 e 14 dias em relação ao usual de cada dia da semana |
| Movimento da loja | As mesmas medidas para o total da loja, e a parte do item nesse total |
| Ano anterior | Quanto a venda mudou, um ano antes, na semana e na quinzena seguintes |
| Calendário | Dia da semana, dia do mês, época do ano, férias escolares, feriado na véspera, no dia e nos dois dias seguintes |
| Feriados passados | Venda média do item e da loja em feriados anteriores |
| Funcionamento | Se a loja abriu na véspera e se abre no dia seguinte |
| Tamanho e regularidade | Nível de venda do item e da loja, variação e parte dos dias sem venda |

Fonte: elaboração própria.

## Apêndice B – Arquivos usados pelo aplicativo

O aplicativo lê os arquivos do Quadro 3. O arquivo que o visitante envia é usado só durante a visita e não é gravado.

**Quadro 3 – Arquivos do aplicativo**

| Arquivo | Conteúdo |
| --- | --- |
| `modelos/app/` | Árvores de decisão e pesos da rede neural, treinados com as três bases, menos a loja real usada como exemplo |
| `dados_app/exemplo_padaria_rotisseria.*` | Exemplo simulado, com venda por item e dia, preço, custo e hora em que o item acabou |
| `dados_app/exemplo_venda_por_hora.csv` | A mesma loja simulada, com a venda de cada hora |
| `dados_app/exemplo_loja_real_alemanha.csv` | Vendas reais de três produtos de uma loja da rede alemã |
| `relatorios/*.json` | Medidas de erro, sobra, falta e base |

Fonte: elaboração própria.

## Licenças

O exemplo `exemplo_loja_real_alemanha.csv` deriva da base de padaria do pacote ddop, distribuído sob a licença BSD de três cláusulas, reproduzida em `licencas/ddop.txt`. A base de produtos frescos (Wang *et al*., 2025) está sob a licença CC BY 4.0. A base da padaria francesa (Gimbert, 2022) tem direitos reservados aos autores e não é redistribuída aqui. Os demais exemplos são simulados.
