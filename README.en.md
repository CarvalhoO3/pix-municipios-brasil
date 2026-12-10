# Pix in Brazil, city by city

[![Dashboard preview: 81.6% of Campinas residents paid with Pix in Nov 2026, with the state map and the city search on mobile](graficos/capa-readme.png)](https://carvalhoo3.github.io/pix-municipios-brasil/painel.html)

**Question:** where did Pix (Brazil's instant payment system) catch on fastest, and how do Campinas and its metro area compare?

**Result:** in Nov 2026, **81.6% of Campinas residents made at least one Pix payment in the month**, versus 73.2% for Brazil as a whole. Half of all Pix transfers in the country (51.1%) now go to businesses.

**[Open the dashboard](https://carvalhoo3.github.io/pix-municipios-brasil/painel.html)** (in Portuguese; search any Brazilian city)

![Share of residents paying with Pix each month, Campinas vs. Brazil](graficos/adocao_campinas_brasil.png)

## Key findings

- Campinas took 11 months (Oct 2021) for half of its residents to pay with Pix in a month, 28th out of 319 cities with 100k+ people. The fastest took 8 months.
- In the Campinas metro area (20 cities), the share ranges from 72.0% to 86.0%; Campinas ranks 4th.
- The share of Pix transfers received by businesses went from 17.0% in 2021 to 50.7% in 2026 (Jan to Nov).
- 112,715 businesses received Pix in Campinas in Nov 2026, 15.8% more than a year before.

## Data

- Pix: [Banco Central do Brasil, Pix statistics](https://dadosabertos.bcb.gov.br/dataset/pix), resource "Transações Pix por Município" (Olinda API). License: Open Database License (ODbL).
- Population: IBGE 2022 Census, [SIDRA table 4709](https://sidra.ibge.gov.br/tabela/4709). Federal open data (Decree 8,777/2016).
- Nov 2020 to Nov 2026, 73 months, 5,570 municipalities.

## How it works

`coletor.py` downloads the raw data (standard library only, re-runnable). `analise.py` loads it into SQLite and runs the 9 SQL queries in `sql/` (CTEs, `LAG`, `ROW_NUMBER`, `RANK`), then writes the CSVs, charts, README conclusions and the dashboard.

```
python -m venv .venv
.venv\Scripts\python -m pip install pandas matplotlib
.venv\Scripts\python -I coletor.py
.venv\Scripts\python -I analise.py
```

Main caveat: the denominator is the 2022 Census population, so a few cities go above 100% and are left out of the rankings. See the Portuguese README for all limitations.
