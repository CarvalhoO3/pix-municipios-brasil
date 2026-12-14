# Pix in Campinas: ahead of Brazil, in the middle of its size class

[Português](README.md) · English

In Nov 2026, **81.6% of Campinas residents** made at least one Pix payment (Brazil's instant payment system) during the month, 8.4 points above Brazil as a whole (73.2%). But the typical city with 500,000 people or more is also 8.7 points above the national figure. Against the other 40 cities of that size, Campinas sits **0.3 points below the median** (95% bootstrap interval: -2.6 to +2.6 points), ranking 22nd of 41. Its lead over Brazil tracks its size.

Interactive dashboard (in Portuguese), with a search for any of the 5,570 municipalities: https://carvalhoo3.github.io/pix-municipios-brasil/painel.html

[![Dashboard: the question about Campinas and city size, the 81.6% figure and the state map](graficos/capa-readme.png)](https://carvalhoo3.github.io/pix-municipios-brasil/painel.html)

## The claim I checked

The first version of this project said Campinas had "taken the lead" on Pix. The number was right, but the comparison was weak: Campinas has 1,139,047 residents (2022 Census), and cities with 500,000 people or more adopted Pix earlier in all 5 regions of the country. For someone choosing where to pilot a payment product, the useful question is:

> Does Campinas use Pix more than cities of the same size, or does it just follow its size class?

Metric: individuals who paid at least one Pix in the month, as counted by the Central Bank for the municipality, divided by the 2022 Census population. Data: 73 months (Nov 2020 to Nov 2026) for 5,570 municipalities.

## Findings

![Campinas among the 41 cities with 500,000+ residents](graficos/campinas_entre_pares.png)

- Campinas is in the bulk of large cities; the median of the other 40 is 81.9%. Restricting to the 17 large cities in the Southeast, the gap is +0.2 points (interval -1.5 to +3.2). Both intervals comfortably include zero.
- Size also shows up in speed. The 41 cities with 500,000+ residents took a median of 13 months for half of their residents to pay with Pix in a month; the 278 cities with 100,000 to 500,000 took 22. That is a 9-month gap (95% interval: 5 to 11; permutation p < 0.001). The gap appears in all 5 regions, from 6 to 16 months, and p stays below 0.001 when the size label is shuffled only within each region, so the gap does not come from the mix of the 5 regions. The test does not separate state, metro area or state capital, and the data has no income, bank branch or age figures; any of them could vary with city size.
- Spearman correlation between population and months to 50%: -0.56 (95% interval: -0.64 to -0.47).
- Half of all Pix transfers in Brazil (51.1% in Nov 2026) now go to businesses, up from 17.0% over 2021. In Campinas, 112,715 businesses received Pix in Nov 2026, 15.8% more than a year earlier.

## The query behind the comparison

[`sql/10_porte_e_pares.sql`](sql/10_porte_e_pares.sql) puts each city in a size band and compares it only with that band. SQLite has no median function, so the median comes from row numbering: `ROW_NUMBER` orders the cities, `COUNT(*) OVER` gives the band size, and a filter keeps the middle row (or the two middle rows). `RANK` and `PERCENT_RANK` give each city's position inside its band. Nine more queries in `sql/` (CTEs, `LAG`, `ROW_NUMBER`, `RANK`) feed the rest of the results and the dashboard.

The SQL median includes the city itself (81.72% in the 500,000+ band). The text and dashboard use the median of the other 40, without Campinas.

## Uncertainty

The 81.6% has no confidence interval: the Central Bank counts every account, so the figure is a full count with no sampling error. Strictly, the peer group is also complete: the 41 cities are every Brazilian city with 500,000+ residents. The bootstrap interval therefore answers a hypothetical question. It treats the 40 peers as a sample of possible cities of that size and shows how much the median would move under another draw of them: I resample the 40 with replacement 10,000 times (fixed seed) and take the 2.5th and 97.5th percentiles of Campinas minus the resampled median. Campinas's rank, 22nd of 41, does not depend on that assumption, so I report it alongside. The 9-month gap is tested by permutation, once across all 319 cities and once shuffling only within regions; the gap survives both. Outputs: `resultados/estatistica.csv` and `resultados/estatistica_porte_regiao.csv`.

## Where the metric breaks

- The denominator is the 2022 Census population, children included, fixed for every month. In Nov 2026, 5 cities go above 100% (Pacaraima, on the Venezuelan border, reaches 940.1%), so they are left out of every ranking.
- The API documentation does not say how a person is assigned to a municipality; I assume it is the account's registered address.
- Pix received by businesses is booked at the company's headquarters, and a few payment companies receive millions of transfers a month. Per city, the business measure is the number of companies that received Pix in the month.
- The 500,000+ group has only 2 cities in the North and 5 each in the South and Center-West, so within-region gaps there rest on few cases.

## Decisions

I started with Campinas versus Brazil and wrote that the city was ahead. Splitting cities by size made that lead disappear, so the comparison with same-size cities became the headline. Comparing cities by Pix received by businesses did not work: the Campinas series jumped by tens of millions of transactions and dropped back within a month, a payment company effect, so I switched to counting businesses. I used medians because a few cities at the edges of the 72.6% to 88.3% range would pull a mean. I dropped a municipality-level map because the file would be too heavy on a phone.

Next: use yearly IBGE population estimates (adults only, if possible) as the denominator, replace the two size bands with a model on log population plus region, and schedule a monthly refresh with GitHub Actions.

## Run it

```
python -m venv .venv
.venv\Scripts\python -m pip install pandas numpy matplotlib
.venv\Scripts\python -I coletor.py
.venv\Scripts\python -I analise.py
```

## Sources and licenses

- Pix: [Pix statistics](https://dadosabertos.bcb.gov.br/dataset/pix), Banco Central do Brasil, resource "Transações Pix por Município" (Olinda API). The dataset page lists the Open Data Commons Open Database License (ODbL); the aggregated CSVs in `resultados/` are derived from it and keep the same license.
- Population: IBGE 2022 Census, [SIDRA table 4709](https://sidra.ibge.gov.br/tabela/4709); state outlines from the [IBGE mesh API](https://servicodados.ibge.gov.br/api/docs/malhas?versao=3). Brazilian federal open data, free to use with attribution ([Decree 8,777/2016](https://www.planalto.gov.br/ccivil_03/_ato2015-2018/2016/decreto/d8777.htm)).
- Code: MIT license ([LICENSE](LICENSE)).

By Luan Carvalho. SQL (SQLite), Python (pandas, numpy, matplotlib) and a dependency-free HTML, CSS and JavaScript dashboard.
