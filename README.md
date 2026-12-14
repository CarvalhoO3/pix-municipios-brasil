# Pix em Campinas: à frente do Brasil, no meio do seu porte

Português · [English](README.en.md)

Em nov/2026, **81,6% dos moradores de Campinas** pagaram ao menos um Pix no mês, 8,4 pontos acima do Brasil (73,2%). Só que a cidade típica com 500 mil habitantes ou mais também fica 8,7 pontos acima do país. Contra as outras 40 cidades desse porte, Campinas está **0,3 ponto abaixo da mediana** (intervalo de 95% por bootstrap: -2,6 a +2,6 pontos), na 22ª posição de 41. A vantagem sobre o Brasil acompanha o tamanho da cidade.

Painel interativo, com busca por qualquer um dos 5.570 municípios: https://carvalhoo3.github.io/pix-municipios-brasil/painel.html

[![Painel: a pergunta sobre Campinas e o porte, o número 81,6% e o mapa dos estados](graficos/capa-readme.png)](https://carvalhoo3.github.io/pix-municipios-brasil/painel.html)

## A afirmação que testei

A primeira versão deste projeto dizia que Campinas tinha saído na frente no Pix. O número era verdadeiro (81,6% contra 73,2% do Brasil), mas a comparação era fraca: Campinas tem 1.139.047 moradores no Censo 2022, e as cidades com 500 mil habitantes ou mais adotaram o Pix mais cedo nas 5 regiões do país. Para quem decide onde testar um produto de pagamento ou como planejar o caixa de uma loja, a pergunta útil é outra:

> Campinas usa mais Pix do que as cidades do mesmo tamanho, ou só acompanha o seu porte?

Medida: pessoas físicas que pagaram ao menos um Pix no mês, na conta do município, divididas pela população do Censo 2022. Base: 73 meses (nov/2020 a nov/2026) de 5.570 municípios.

## O que os dados mostram

![Campinas entre as 41 cidades com 500 mil habitantes ou mais](graficos/campinas_entre_pares.png)

Campinas fica dentro do bolo das cidades grandes, com a mediana das outras 40 em 81,9%. Se olho só as 17 do Sudeste, a diferença vira +0,2 ponto (intervalo de -1,5 a +3,2). Nas duas contas o intervalo passa pelo zero com folga.

O porte pesa também na velocidade. As 41 cidades com 500 mil habitantes ou mais levaram, na mediana, 13 meses até metade dos moradores pagar com Pix no mês; as 278 de 100 a 500 mil levaram 22. São 9 meses de diferença (intervalo de 95%: 5 a 11; p < 0,001 num teste de permutação). A diferença aparece nas 5 regiões, de 6 a 16 meses, e o p continua < 0,001 quando embaralho o porte só dentro de cada região. Isso mostra que a diferença não vem da mistura entre as 5 regiões. O teste não separa estado, região metropolitana nem capital, e a base não traz renda, agências bancárias ou idade dos moradores; qualquer uma dessas coisas pode variar junto com o tamanho da cidade.

Lista completa, reescrita pelo `analise.py` a cada execução:

<!-- CONCLUSOES:INICIO -->
1. Porte: entre as 41 cidades com 500 mil habitantes ou mais, Campinas fica em 22º. A mediana das outras 40 é 81,9%, e Campinas fica 0,3 ponto abaixo dela (intervalo de 95% por bootstrap: -2,6 a +2,6 pontos). Só com as 17 do Sudeste, a diferença é de +0,2 ponto (-1,5 a +3,2). Campinas fica 8,4 pontos acima do Brasil, e a cidade típica desse porte, 8,7.
2. Cidade grande chegou antes: a mediana das 41 cidades com 500 mil habitantes ou mais levou 13 meses até metade dos moradores pagar com Pix; a das 278 de 100 a 500 mil levou 22. São 9 meses de diferença (intervalo de 95%: 5 a 11; permutação p < 0,001). Embaralhando só dentro de cada região, p < 0,001, e nas 5 regiões a cidade grande chegou antes.
3. Hoje: em nov/2026, 81,6% dos moradores de Campinas pagaram ao menos um Pix no mês, contra 73,2% no Brasil e 79,7% na Região Metropolitana de Campinas. Entre as 318 cidades com 100 mil habitantes ou mais que entram no ranking, Campinas fica em 54º.
4. Velocidade: Campinas levou 11 meses para metade dos moradores pagar com Pix no mês (out/2021) e ficou em 28º entre as 319 cidades com 100 mil habitantes ou mais. As mais rápidas, com 8 meses (jul/2021), foram Queimados (RJ), Brasília (DF), Salvador (BA) e Curitiba (PR). A mais lenta foi Breves (PA), com 59 meses. Cidade maior tendeu a chegar antes: a correlação de Spearman entre população e meses foi de -0,56 (intervalo de 95%: -0,64 a -0,47), uma relação moderada.
5. Região: na RMC, a maior parte de moradores pagando com Pix está em Paulínia (86,0%) e a menor em Santo Antônio de Posse (72,0%). Campinas é a 4ª das 20 cidades. Os Pix pagos por moradores de Campinas cresceram 11,4% em 12 meses, e cada morador fez em média 29,3 Pix no mês.
6. Pessoa física x empresa: no Brasil, a parte dos Pix recebidos por empresas passou de 17,0% em 2021 para 50,7% em 2026 (jan a nov). Em nov/2026 foram 51,1%. O Pix médio recebido por empresa em 2026 foi de R$ 552,56, e o recebido por pessoa, R$ 319,71.
7. Empresas recebendo Pix: em Campinas, 112.715 empresas receberam Pix em nov/2026, 2,3 vezes o número de nov/2021 (49.057) e 15,8% a mais que um ano antes. São 99,0 empresas por mil moradores, contra 62,5 no Brasil.
<!-- CONCLUSOES:FIM -->

Para um comércio de Campinas, isso quer dizer que 81,6% dos moradores já pagaram com Pix no mês e que o número de empresas recebendo Pix na cidade cresceu 15,8% em um ano. Para quem planeja produto, Campinas serve de amostra do que acontece nas cidades grandes, sem ser um caso fora da curva.

## A consulta que monta a comparação

[`sql/10_porte_e_pares.sql`](sql/10_porte_e_pares.sql) separa as cidades por porte e compara cada uma só com a própria faixa. O SQLite não tem função de mediana, então ela sai da numeração das linhas: `ROW_NUMBER` dá a ordem, `COUNT(*) OVER` dá o tamanho do grupo e o `WHERE` pega o valor do meio (ou os dois do meio).

```sql
WITH ultimo AS (
    SELECT m.municipio_ibge, m.nome, m.uf, m.populacao,
           CASE WHEN m.populacao >= 500000 THEN '500 mil ou mais'
                ELSE '100 a 500 mil' END AS porte,
           100.0 * p.qt_pes_pagador_pf / m.populacao AS pct_pagaram
    FROM pix p
    JOIN municipios m ON m.municipio_ibge = p.municipio_ibge
    WHERE p.anomes = (SELECT MAX(anomes) FROM pix)
      AND m.populacao >= 100000
),
no_porte AS (
    SELECT u.*,
           ROW_NUMBER()   OVER (PARTITION BY porte ORDER BY pct_pagaram)      AS ordem_crescente,
           COUNT(*)       OVER (PARTITION BY porte)                           AS cidades_no_porte,
           RANK()         OVER (PARTITION BY porte ORDER BY pct_pagaram DESC) AS posicao_no_porte,
           PERCENT_RANK() OVER (PARTITION BY porte ORDER BY pct_pagaram)      AS percentil
    FROM ultimo u
    WHERE pct_pagaram <= 100
),
mediana AS (
    SELECT porte, AVG(pct_pagaram) AS mediana_porte
    FROM no_porte
    WHERE ordem_crescente IN ((cidades_no_porte + 1) / 2, (cidades_no_porte + 2) / 2)
    GROUP BY porte
)
SELECT n.porte, n.posicao_no_porte, n.nome, n.uf,
       ROUND(n.pct_pagaram - md.mediana_porte, 2) AS dif_mediana_porte, ...
FROM no_porte n JOIN mediana md ON md.porte = n.porte;
```

A mediana do SQL inclui a própria cidade (81,72% na faixa de 500 mil ou mais, coluna `mediana_porte`). No texto e no painel uso a mediana das outras 40, sem Campinas, que é a comparação honesta para ela.

As outras nove consultas rodam no mesmo pipeline:

| Arquivo | O que responde | Recursos de SQL |
|---|---|---|
| `01_brasil_mensal.sql` | Pix no Brasil mês a mês, contra o mesmo mês do ano anterior | `LAG` |
| `02_velocidade_adocao.sql` | Meses até metade dos moradores pagar com Pix, cidades de 100 mil ou mais | CTE, `ROW_NUMBER`, `RANK` |
| `03_campinas_regiao.sql` | As 20 cidades da RMC e o crescimento em 12 meses | `LAG` por cidade, `ROW_NUMBER` |
| `04_pessoa_fisica_empresa.sql` | Parte dos Pix e do valor que vai para empresas, por ano | agregação condicional |
| `05_estados.sql` | Estados no último mês | `RANK` |
| `06_cidades_painel.sql` | Uma linha por município, para a busca do painel | CTE, `RANK`, pivô por ano |
| `07_empresas_recebendo.sql` | Empresas que receberam Pix: Campinas, resto da RMC e Brasil | `LAG` |
| `08_serie_campinas_rmc_brasil.sql` | Série mensal de Campinas, RMC e Brasil | `UNION ALL` e soma condicional |
| `09_campinas_cuidado_sede.sql` | Por que a medida por cidade é o número de empresas que recebem Pix | razão por mês |

## Como medi a incerteza

O 81,6% não tem intervalo. O Banco Central conta todas as contas do país, então ele é uma contagem, sem erro de amostra. O erro possível está no denominador (ver a seção seguinte), e esse nenhum intervalo estatístico resolve.

O mesmo vale, a rigor, para o grupo de comparação: as 41 cidades com 500 mil habitantes ou mais são todas as cidades desse porte no país. O intervalo da comparação responde a uma pergunta hipotética. Ele trata as 40 cidades como amostra de cidades possíveis desse porte e mostra quanto a mediana mudaria se o grupo fosse outro sorteio delas: sorteio as 40 de novo, com reposição, 10.000 vezes, e guardo a diferença de Campinas para a mediana de cada sorteio. O intervalo de 95% vai do percentil 2,5 ao 97,5 desses sorteios, e a semente é fixa, então os números se repetem a cada execução. Por isso mostro junto a posição de Campinas no grupo, 22ª de 41, que não depende dessa suposição.

Para a diferença de 9 meses uso dois testes de permutação. No primeiro embaralho o rótulo "500 mil ou mais" entre as 319 cidades e conto quantas vezes o acaso produz uma diferença de medianas tão grande quanto a real: nenhuma em 10.000, por isso o p fica abaixo de 0,001. No segundo embaralho só dentro de cada região, porque as regiões diferem nas duas coisas que o teste compara. Entre as cidades de 100 a 500 mil, a mediana até 50% vai de 19 meses no Sudeste a 29 no Nordeste. E a parte de cidades de 500 mil ou mais muda de região para região: 7,7% no Norte (2 de 26), 9,1% no Sul, 12,1% no Sudeste, 17,2% no Nordeste (11 de 64) e 20,0% no Centro-Oeste, contra 12,9% no conjunto das 319 (coluna `pct_cidades_500mil`). Se a mistura entre regiões produzisse a diferença de meses, esse teste deixaria de encontrá-la. Encontrou.

Tudo está em [`resultados/estatistica.csv`](resultados/estatistica.csv) (estimativa, intervalo, p e tamanho do grupo), [`resultados/estatistica_porte_regiao.csv`](resultados/estatistica_porte_regiao.csv) (as medianas e a composição por região e porte) e [`resultados/estatistica_pares_mediana.csv`](resultados/estatistica_pares_mediana.csv) (cada cidade de 500 mil ou mais contra a mediana das outras 40, sem arredondar: é a coluna "Contra a mediana" do painel).

## Onde esta régua erra

- O denominador é a população do Censo 2022, crianças incluídas, a mesma em todos os meses. Cidade que cresceu depois de 2022 fica com a parte inflada. Em nov/2026, 5 cidades passam de 100%; Pacaraima (RR), na fronteira com a Venezuela, chega a 940,1%, o que sugere contas de quem não mora lá. Essas cidades ficam fora de todos os rankings, e Roraima fica fora do ranking dos estados.
- A documentação da API não diz como uma pessoa é ligada a um município. Supus que seja o endereço cadastrado na conta. Quem mora em Sumaré e tem conta com endereço de Campinas conta para Campinas.
- Pix recebido por empresa fica na cidade da sede da empresa, e algumas empresas de pagamento recebem milhões de Pix por mês. Em Campinas, as transações recebidas por empresas chegam a 64.963.853 em ago/2024 e caem para 7.359.512 em out/2024, enquanto o número de empresas que recebem segue subindo ([`resultados/09_campinas_cuidado_sede.csv`](resultados/09_campinas_cuidado_sede.csv)). Por isso a medida por cidade é o número de empresas que receberam Pix no mês.
- No grupo de 500 mil ou mais há só 2 cidades do Norte, 5 do Sul e 5 do Centro-Oeste. A diferença de meses dentro dessas regiões vem de poucos casos.
- O bootstrap trata as 40 cidades como intercambiáveis. Se as cidades grandes formam grupos parecidos entre si (as capitais, por exemplo), o intervalo real pode ser mais largo.
- 0,05% dos Pix pagos por pessoas físicas vêm sem município e entram só no total do Brasil. Boa Esperança do Norte (MT), criada depois do Censo 2022, não tem população e fica fora das contas por cidade.
- Nov/2020 tem só a segunda metade do mês: o Pix começou em 16/11/2020.

## Diário das decisões

Comecei pelo número que mais chamava atenção, Campinas contra o Brasil, e escrevi na primeira versão que a cidade tinha saído na frente. Quando separei as cidades por porte, a vantagem sumiu: Campinas fica no meio das cidades grandes. Troquei a manchete do projeto por essa comparação, porque é ela que aguenta uma pergunta difícil.

Tentei comparar cidades pelo número de Pix recebidos por empresas. Não funcionou: a série de Campinas tinha um salto de dezenas de milhões de transações que some de um mês para o outro, coisa de empresa de pagamento com sede na cidade. Passei a contar empresas que receberam Pix, que não sofre com isso, e deixei a divisão de transações entre pessoa e empresa só no total do país.

Pensei em pôr um intervalo de confiança no 81,6% e desisti, porque não há amostra. Na comparação com o grupo também não há, já que as 41 cidades são todas as do porte. Mantive ali o bootstrap, dizendo que ele trata o grupo como amostra de cidades possíveis, e pus ao lado a posição de Campinas, que não depende disso.

Usei mediana em vez de média no grupo porque a faixa vai de 72,6% a 88,3% e poucas cidades nas pontas puxariam a média. No tempo até 50%, a mediana também segura cidades como Breves (PA), que levou 59 meses.

No painel, desisti de um mapa por município: o arquivo ficaria pesado para abrir no celular. Fiquei com o mapa dos 27 estados, desenhado em SVG pelo próprio `analise.py`, e a busca por cidade cobre o resto.

## Próximos passos

1. Trocar o denominador pela estimativa de população do IBGE de cada ano e, se der, só por adultos, que são quem tem conta. Isso deve reduzir as cidades acima de 100%.
2. Medir o efeito do porte com um modelo (parte que paga com Pix contra o logaritmo da população, com região), em vez de duas faixas, e listar as cidades muito acima ou muito abaixo do esperado para o seu tamanho.
3. Rodar o `coletor.py` e o `analise.py` todo mês num agendamento do GitHub Actions, para o painel acompanhar o Banco Central sem trabalho manual.

## Reproduzir

Python 3.10 ou mais novo, com pandas, numpy e matplotlib:

```
python -m venv .venv
.venv\Scripts\python -m pip install pandas numpy matplotlib
.venv\Scripts\python -I coletor.py     # baixa os 73 meses da API (demora na primeira vez)
.venv\Scripts\python -I analise.py     # banco SQLite, 10 consultas, estatística, gráficos, painel
```

As imagens de divulgação saem de prints reais do painel, com `previews.py` (precisa de `pip install playwright` e `playwright install chromium`).

## Fonte, licenças e créditos

- Pix: [Estatísticas do Pix](https://dadosabertos.bcb.gov.br/dataset/pix), Banco Central do Brasil, recurso "Transações Pix por Município" da [API Olinda](https://olinda.bcb.gov.br/olinda/servico/Pix_DadosAbertos/versao/v1/documentacao). A página do conjunto indica a licença Open Data Commons Open Database License (ODbL). Os CSV agregados em `resultados/` derivam dessa base e seguem a mesma licença.
- População: Censo 2022 do IBGE, [tabela 4709 do SIDRA](https://sidra.ibge.gov.br/tabela/4709). Contorno dos estados: [API de malhas do IBGE](https://servicodados.ibge.gov.br/api/docs/malhas?versao=3). Dados abertos federais, de livre utilização citando a fonte ([Decreto 8.777/2016](https://www.planalto.gov.br/ccivil_03/_ato2015-2018/2016/decreto/d8777.htm)).
- Região Metropolitana de Campinas: os 20 municípios da Lei Complementar estadual 870/2000, com Morungaba incluída pela Lei Complementar 1.234/2014.
- Os dados brutos ficam fora do repositório, na pasta `dados/`.
- Código sob licença MIT ([LICENSE](LICENSE)).

Feito por Luan Carvalho com SQL (SQLite), Python (pandas, numpy, matplotlib) e um painel em HTML, CSS e JavaScript sem bibliotecas.
