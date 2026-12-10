# Pix no Brasil, cidade por cidade

[![Painel Pix no Brasil, cidade por cidade: 81,6% dos moradores de Campinas pagaram com Pix em nov/2026, com o mapa dos estados e a busca por cidade no celular](graficos/capa-readme.png)](https://carvalhoo3.github.io/pix-municipios-brasil/painel.html)

**Pergunta:** em quais cidades o Pix pegou mais rápido, e onde Campinas e a região ficam nessa história?

**Resultado:** em nov/2026, **81,6% dos moradores de Campinas pagaram ao menos um Pix no mês**, contra 73,2% no Brasil. E metade dos Pix do país (51,1%) já vai para empresas.

**[Ver o painel](https://carvalhoo3.github.io/pix-municipios-brasil/painel.html)** (mapa dos estados e busca por qualquer cidade do Brasil)

![Parte dos moradores que pagou com Pix em cada mês, Campinas e Brasil](graficos/adocao_campinas_brasil.png)

## Perguntas de negócio

1. Quais cidades adotaram o Pix mais rápido, olhando a parte dos moradores que usa?
2. Como Campinas e a Região Metropolitana de Campinas (RMC) se comparam com o resto do país?
3. Quem recebe os Pix: pessoa física ou empresa?
4. O que isso significa para um comércio pequeno?

## Dados

- **Pix:** [Estatísticas do Pix](https://dadosabertos.bcb.gov.br/dataset/pix), do Banco Central do Brasil, recurso "Transações Pix por Município" da [API Olinda](https://olinda.bcb.gov.br/olinda/servico/Pix_DadosAbertos/versao/v1/documentacao). Para cada município e mês: quantidade e valor de Pix pagos e recebidos por pessoa física e por empresa, e quantas pessoas e empresas pagaram ou receberam.
- **Licença do Pix:** Open Data Commons Open Database License (ODbL), indicada na [página do conjunto no Portal de Dados Abertos do BCB](https://dadosabertos.bcb.gov.br/dataset/pix). Uso livre citando a fonte; quem redistribuir a base precisa manter a mesma licença.
- **População:** Censo 2022 do IBGE, [tabela 4709 do SIDRA](https://sidra.ibge.gov.br/tabela/4709) (população residente). Dado aberto federal, reuso livre citando a fonte ([Decreto 8.777/2016](https://www.planalto.gov.br/ccivil_03/_ato2015-2018/2016/decreto/d8777.htm), art. 2º e 3º).
- **Mapa dos estados:** contorno das 27 unidades da federação da [API de malhas do IBGE](https://servicodados.ibge.gov.br/api/docs/malhas?versao=3) (versão 3, qualidade mínima). Também é dado aberto federal, de livre utilização citando a fonte ([Decreto 8.777/2016](https://www.planalto.gov.br/ccivil_03/_ato2015-2018/2016/decreto/d8777.htm), art. 4º). O `analise.py` transforma o contorno em desenho SVG dentro do painel (cerca de 50 KB, 16 KB comprimido).
- **Região Metropolitana de Campinas:** os 20 municípios da Lei Complementar estadual 870/2000, com Morungaba, incluída pela Lei Complementar 1.234/2014. Os códigos do IBGE foram conferidos contra os nomes do Censo.
- **Período:** nov/2020 (lançamento do Pix, em 16/11/2020) a nov/2026, 73 meses, 5.570 municípios. Dezembro de 2026 fica de fora porque ainda não terminou.
- **Tamanho:** os dados brutos têm cerca de 60 MB e ficam fora do git (pasta `dados/`). O repositório guarda só os resultados agregados.

## O que foi feito

1. `coletor.py` baixa os 73 meses da API do Banco Central (um arquivo por mês) , a população e o contorno dos estados do IBGE. Usa só a biblioteca padrão do Python, faz 4 downloads ao mesmo tempo e pode rodar de novo: pula o que já tem, menos os 3 últimos meses, que o Banco Central pode revisar.
2. `analise.py` confere os arquivos (mês certo, nenhum município repetido, nenhum valor negativo, nenhum mês pela metade), monta um banco SQLite e roda as 9 consultas da pasta `sql/`. Cada resultado vira um CSV em `resultados/`.
3. O mesmo script gera os gráficos, o mapa dos estados, `resultados/numeros.json`, `resultados/conclusoes.md`, o trecho de conclusões deste README e o `painel.html`.

### A régua principal

**Parte dos moradores que pagou com Pix no mês** = pessoas físicas que fizeram ao menos um Pix no mês, na conta do município / população do Censo 2022.

E para "adotou mais rápido": **quantos meses, desde nov/2020, até essa parte chegar a 50% pela primeira vez**, entre as 319 cidades com 100 mil habitantes ou mais.

### SQL à mostra

Trecho de [`sql/02_velocidade_adocao.sql`](sql/02_velocidade_adocao.sql), com CTE e funções de janela. `ROW_NUMBER` acha o primeiro mês de cada cidade acima de 50% e `RANK` monta o ranking:

```sql
WITH taxa AS (
    SELECT p.anomes, p.municipio_ibge, m.nome, m.uf, m.populacao,
           100.0 * p.qt_pes_pagador_pf / m.populacao AS pct_pagaram,
           (p.anomes / 100 - 2020) * 12 + (p.anomes % 100) - 11 AS meses_desde_lancamento
    FROM pix p
    JOIN municipios m ON m.municipio_ibge = p.municipio_ibge
    WHERE m.populacao >= 100000
),
primeira_vez AS (            -- primeiro mês com 50% ou mais
    SELECT municipio_ibge, anomes, meses_desde_lancamento,
           ROW_NUMBER() OVER (PARTITION BY municipio_ibge ORDER BY anomes) AS ordem
    FROM taxa
    WHERE pct_pagaram >= 50
)
SELECT RANK() OVER (ORDER BY f.meses_desde_lancamento IS NULL, f.meses_desde_lancamento,
                             ROUND(u.pct_pagaram, 1) DESC) AS posicao, ...
```

E o crescimento em 12 meses de [`sql/03_campinas_regiao.sql`](sql/03_campinas_regiao.sql), com `LAG` dentro de cada cidade:

```sql
LAG(p.qt_pagador_pf, 12) OVER (PARTITION BY m.municipio_ibge ORDER BY p.anomes) AS pix_12m_antes
```

| Arquivo | Pergunta |
|---|---|
| `01_brasil_mensal.sql` | Pix no Brasil mês a mês, com crescimento contra o ano anterior (LAG) |
| `02_velocidade_adocao.sql` | Meses até metade dos moradores usar, ranking das cidades grandes (ROW_NUMBER, RANK) |
| `03_campinas_regiao.sql` | As 20 cidades da RMC no último mês, crescimento em 12 meses (LAG, ROW_NUMBER) |
| `04_pessoa_fisica_empresa.sql` | Parte dos Pix e do valor que vai para empresas, por ano |
| `05_estados.sql` | Estados no último mês (RANK) |
| `06_cidades_painel.sql` | Todas as cidades, para a busca do painel |
| `07_empresas_recebendo.sql` | Empresas que receberam Pix: Campinas, resto da RMC e Brasil (LAG) |
| `08_serie_campinas_rmc_brasil.sql` | Série mensal da parte dos moradores que pagou com Pix |
| `09_campinas_cuidado_sede.sql` | Por que, por cidade, conto empresas e não transações recebidas |

## Conclusões

Números gerados pelo `analise.py` (também em `resultados/conclusoes.md` e `resultados/numeros.json`):

<!-- CONCLUSOES:INICIO -->
1. Hoje: em nov/2026, 81,6% dos moradores de Campinas pagaram ao menos um Pix no mês, contra 73,2% no Brasil e 79,7% na Região Metropolitana de Campinas. Entre as 318 cidades com 100 mil habitantes ou mais que entram no ranking, Campinas fica em 54º.
2. Velocidade: Campinas levou 11 meses para metade dos moradores pagar com Pix no mês (out/2021) e ficou em 28º entre 319 cidades grandes. As mais rápidas, com 8 meses (jul/2021), foram Queimados (RJ), Brasília (DF), Salvador (BA) e Curitiba (PR). A mais lenta foi Breves (PA), com 59 meses. Cidade maior tendeu a chegar antes: a correlação de Spearman entre população e meses foi de -0,56, uma relação moderada.
3. Região: na RMC, a maior parte de moradores pagando com Pix está em Paulínia (86,0%) e a menor em Santo Antônio de Posse (72,0%). Campinas é a 4ª das 20 cidades. Os Pix pagos por moradores de Campinas cresceram 11,4% em 12 meses, e cada morador fez em média 29,3 Pix no mês.
4. Pessoa física x empresa: no Brasil, a parte dos Pix recebidos por empresas passou de 17,0% em 2021 para 50,7% em 2026 (jan a nov). Em nov/2026 foram 51,1%. O Pix médio recebido por empresa em 2026 foi de R$ 552,56, e o recebido por pessoa, R$ 319,71.
5. Empresas recebendo Pix: em Campinas, 112.715 empresas receberam Pix em nov/2026, 2,3 vezes o número de nov/2021 (49.057) e 15,8% a mais que um ano antes. São 99,0 empresas por mil moradores, contra 62,5 no Brasil.
<!-- CONCLUSOES:FIM -->

![As cidades grandes mais rápidas e Campinas](graficos/velocidade_adocao.png)

![Região Metropolitana de Campinas](graficos/regiao_campinas.png)

![Pix recebidos por empresas no Brasil, por ano](graficos/pix_para_empresas.png)

## O que eu faria com isso (comércio pequeno)

- **Aceitar Pix no caixa.** Em Campinas, 8 de cada 10 moradores pagaram com Pix no último mês. É a forma de pagar que a maioria já tem no bolso.
- **Contar com a concorrência já aceitando.** Metade dos Pix do país vai para empresas, e o número de empresas que recebem Pix em Campinas cresceu 15,8% em um ano.
- **Receber numa chave da empresa (CNPJ), separada da conta pessoal.** O caixa fica mais fácil de conferir, e é assim que os dados do Banco Central enxergam o comércio.

É uma leitura de dados históricos agregados, não recomendação financeira. Tarifas e condições de cada banco não entram nesta análise.

## Limitações

- **População do Censo 2022 para todos os meses.** A população não muda mês a mês na conta, e inclui crianças. Onde a cidade cresceu depois de 2022, ou onde muita gente tem conta com endereço ali, a parte passa de 100%: são 5 cidades em nov/2026 (Pacaraima, em Roraima, chega a 940%, o que sugere contas de pessoas que não moram na cidade, como migrantes da fronteira). Essas cidades ficam fora dos rankings. Roraima, pelo mesmo motivo, fica fora do ranking dos estados.
- **De onde vem o município.** A documentação da API não explica como cada pessoa ou empresa é ligada a um município. Supus que é o endereço cadastrado na conta.
- **Pix recebidos por empresas ficam na cidade da sede.** Algumas empresas de pagamento recebem milhões de Pix por mês, e isso infla a conta da cidade onde elas estão (em Campinas, as transações recebidas por empresas chegam a quase 65 milhões em ago/2024 e caem para 7,4 milhões em out/2024, enquanto o número de empresas que recebem Pix segue subindo; veja `resultados/09_campinas_cuidado_sede.csv`). Por isso, por cidade, conto **empresas que receberam Pix**, e não transações. A divisão de transações entre pessoa física e empresa só é feita no total do Brasil.
- **Cidades pequenas.** Os rankings usam só cidades com 100 mil habitantes ou mais; nas menores, poucos moradores mudam muito a conta. A busca do painel mostra todas.
- **Fora da conta por cidade:** 0,05% dos Pix pagos por pessoas físicas vêm sem município (entram só no total do Brasil), e Boa Esperança do Norte (MT), criada depois do Censo 2022, não tem população.
- **Nov/2020** tem só a segunda metade do mês.
- Os números mostram associação, não causa. A correlação entre tamanho da cidade e velocidade não diz que ser grande faz adotar mais rápido.

## Como rodar

Precisa de Python 3.10 ou mais novo com pandas e matplotlib:

```
python -m venv .venv
.venv\Scripts\python -m pip install pandas matplotlib
.venv\Scripts\python -I coletor.py     # baixa os dados (uns 20 minutos na primeira vez)
.venv\Scripts\python -I analise.py     # gera resultados, gráficos, README e painel
```

As imagens de divulgação (capa deste README, `og.png` da prévia do link e a imagem do post) saem de prints reais do painel, montados em `previews/composicao.html`:

```
.venv\Scripts\python -m pip install playwright
.venv\Scripts\python -m playwright install chromium
.venv\Scripts\python -I previews.py
```

Para atualizar com um mês novo, é só rodar o `coletor.py` e o `analise.py` de novo (e o `previews.py`, para refazer as imagens).

## Ferramentas

SQL (SQLite, com CTE e funções de janela), Python (pandas, matplotlib, biblioteca padrão para a coleta), HTML, CSS e JavaScript sem biblioteca externa no painel. Mapa em SVG desenhado pelo próprio `analise.py`, sem biblioteca de mapas. Painel e imagens de divulgação conferidos e gerados com Playwright (1440 px, 390 px e 360 px).

[English version](README.en.md)
