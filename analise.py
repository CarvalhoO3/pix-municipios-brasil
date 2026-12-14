"""
Pix no Brasil, cidade por cidade.

O que faz:
1. Lê os arquivos baixados pelo coletor.py (dados/pix/AAAAMM.csv e
   dados/populacao_censo2022.csv), confere e monta um banco SQLite
   (dados/pix.sqlite, recriado a cada execução).
2. Roda as consultas da pasta sql/ e salva cada resultado em resultados/.
3. Mede a incerteza das comparações (bootstrap e permutação, em numpy) e salva
   resultados/estatistica.csv e resultados/estatistica_porte_regiao.csv.
4. Gera os gráficos em graficos/.
5. Escreve resultados/numeros.json, resultados/conclusoes.md, painel.html
   (a partir de painel_modelo.html) e o trecho de conclusões do README.

Como rodar:  python -I coletor.py   (uma vez, baixa os dados)
             python -I analise.py
"""
import csv
import json
import re
import sqlite3
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

sys.stdout.reconfigure(encoding="utf-8")

PASTA = Path(__file__).resolve().parent
DADOS = PASTA / "dados"
SQL = PASTA / "sql"
GRAFICOS = PASTA / "graficos"
RESULTADOS = PASTA / "resultados"
BANCO = DADOS / "pix.sqlite"

CAMPINAS = 3509502
# Região Metropolitana de Campinas: 20 municípios
# (Lei Complementar estadual 870/2000; Morungaba entrou pela LC 1.234/2014)
RMC = [3501608, 3503802, 3509502, 3512803, 3515152, 3519055, 3519071, 3520509,
       3523404, 3524709, 3531803, 3532009, 3533403, 3536505, 3537107, 3545803,
       3548005, 3552403, 3556206, 3556701]

COLUNAS = {  # coluna da API -> coluna no banco
    "AnoMes": "anomes", "Municipio_Ibge": "municipio_ibge",
    "VL_PagadorPF": "vl_pagador_pf", "QT_PagadorPF": "qt_pagador_pf",
    "VL_PagadorPJ": "vl_pagador_pj", "QT_PagadorPJ": "qt_pagador_pj",
    "VL_RecebedorPF": "vl_recebedor_pf", "QT_RecebedorPF": "qt_recebedor_pf",
    "VL_RecebedorPJ": "vl_recebedor_pj", "QT_RecebedorPJ": "qt_recebedor_pj",
    "QT_PES_PagadorPF": "qt_pes_pagador_pf", "QT_PES_PagadorPJ": "qt_pes_pagador_pj",
    "QT_PES_RecebedorPF": "qt_pes_recebedor_pf", "QT_PES_RecebedorPJ": "qt_pes_recebedor_pj",
}
MESES = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]


def nome_mes(anomes, longo=False):
    ano, mes = divmod(int(anomes), 100)
    if longo:
        return f"{MESES[mes - 1]}/{ano}"
    return f"{MESES[mes - 1]}/{str(ano)[2:]}"


def br(valor, casas=1):
    """Número no formato brasileiro: 1.234,5"""
    texto = f"{valor:,.{casas}f}"
    return texto.replace(",", "X").replace(".", ",").replace("X", ".")


# ---------------------------------------------------------------- 1. banco
def montar_banco():
    arquivos = sorted((DADOS / "pix").glob("*.csv"))
    if not arquivos:
        sys.exit("Sem dados. Rode antes: python -I coletor.py")
    partes = []
    for arq in arquivos:
        df = pd.read_csv(arq, usecols=list(COLUNAS))
        assert df["AnoMes"].nunique() == 1 and str(df["AnoMes"].iloc[0]) == arq.stem, arq
        assert len(df) >= 5500, f"{arq.name} parece incompleto ({len(df)} linhas)"
        assert df["Municipio_Ibge"].dropna().is_unique, f"município repetido em {arq.name}"
        partes.append(df.rename(columns=COLUNAS))
    pix = pd.concat(partes, ignore_index=True)
    numericas = [c for c in pix.columns if c.startswith(("vl_", "qt_"))]
    assert (pix[numericas] >= 0).all().all(), "valor negativo na base"
    # nov/2020 tem só a segunda metade do mês (o Pix começou em 16/11/2020)

    pop = pd.read_csv(DADOS / "populacao_censo2022.csv", encoding="utf-8")
    pop[["nome", "uf"]] = pop["nome_ibge"].str.rsplit(" - ", n=1, expand=True)
    pop = pop.rename(columns={"populacao_2022": "populacao"})
    pop["rmc"] = pop["municipio_ibge"].isin(RMC).astype(int)
    assert pop["rmc"].sum() == 20

    # linha "N/D": transações sem município informado; fica só no total do Brasil
    sem_municipio = pix["municipio_ibge"].isna()
    pct_nd = 100 * pix.loc[sem_municipio, "qt_pagador_pf"].sum() / pix["qt_pagador_pf"].sum()
    sem_pop = set(pix["municipio_ibge"].dropna()) - set(pop["municipio_ibge"])
    sem_pix = set(pop["municipio_ibge"]) - set(pix["municipio_ibge"])

    if BANCO.exists():
        BANCO.unlink()
    con = sqlite3.connect(BANCO)
    pix.to_sql("pix", con, index=False)
    pop[["municipio_ibge", "nome", "uf", "populacao", "rmc"]].to_sql("municipios", con, index=False)
    pop[["municipio_ibge", "populacao"]].to_sql("populacao", con, index=False)
    con.execute("CREATE INDEX ix_pix ON pix (municipio_ibge, anomes)")
    con.commit()
    info = {
        "linhas": len(pix), "meses": pix["anomes"].nunique(),
        "primeiro_mes": int(pix["anomes"].min()), "ultimo_mes": int(pix["anomes"].max()),
        "municipios": pix["municipio_ibge"].nunique(),
        "pct_transacoes_pf_sem_municipio": round(pct_nd, 2),
        "municipios_sem_populacao": sorted(sem_pop), "municipios_sem_pix": sorted(sem_pix),
    }
    print("banco:", info)
    return con, info


def rodar_sql(con):
    res = {}
    for arq in sorted(SQL.glob("*.sql")):
        df = pd.read_sql_query(arq.read_text(encoding="utf-8"), con)
        df.to_csv(RESULTADOS / f"{arq.stem}.csv", index=False, encoding="utf-8")
        res[arq.stem] = df
        print(f"{arq.stem}: {len(df)} linhas")
    return res


# ---------------------------------------------------------------- 2. números
def calcular_numeros(info, res):
    serie = res["08_serie_campinas_rmc_brasil"]
    ult = serie.iloc[-1]
    vel = res["02_velocidade_adocao"]
    camp_vel = vel[vel["municipio_ibge"] == CAMPINAS].iloc[0]
    mais_rapidas = vel[vel["meses_ate_50"] == vel["meses_ate_50"].min()]
    mais_lenta = vel.sort_values(["meses_ate_50", "pct_pagaram_nov2021"]).iloc[-1]
    # cidades maiores adotaram mais rápido? correlação de postos (Spearman)
    # Spearman = correlação de Pearson entre as posições (postos) das duas colunas
    rho = vel["populacao"].rank().corr(vel["meses_ate_50"].rank())
    capitais_rapidas = vel.nsmallest(20, "posicao")

    cid = res["06_cidades_painel"]
    camp = cid[cid["municipio_ibge"] == CAMPINAS].iloc[0]
    grandes = cid[cid["populacao"] >= 100000]
    acima_100 = cid[cid["pct_pagaram"] > 100]
    rmc = res["03_campinas_regiao"]
    camp_rmc = rmc[rmc["municipio_ibge"] == CAMPINAS].iloc[0]
    est = res["05_estados"]
    sp = est[est["uf"] == "SP"].iloc[0]

    br_mensal = res["01_brasil_mensal"]
    br_ult = br_mensal.iloc[-1]
    pfpj = res["04_pessoa_fisica_empresa"].set_index("ano")
    ano_ult = int(pfpj.index.max())
    emp = res["07_empresas_recebendo"]

    def empresas(recorte, anomes):
        return emp[(emp["recorte"] == recorte) & (emp["anomes"] == anomes)].iloc[0]

    e_camp_ini, e_camp = empresas("Campinas", 202111), empresas("Campinas", info["ultimo_mes"])
    e_br = empresas("Brasil", info["ultimo_mes"])
    e_rmc = empresas("Resto da RMC", info["ultimo_mes"])

    n = {
        "periodo": f"{nome_mes(info['primeiro_mes'], True)} a {nome_mes(info['ultimo_mes'], True)}",
        "ultimo_mes": nome_mes(info["ultimo_mes"], True),
        "meses": info["meses"],
        "municipios": int(len(cid)),
        "pct_pix_sem_municipio": float(info["pct_transacoes_pf_sem_municipio"]),
        "pct_campinas": float(ult["campinas"]),
        "pct_rmc": float(ult["rmc"]),
        "pct_brasil": float(ult["brasil"]),
        "pct_campinas_nov2021": float(serie.loc[serie["anomes"] == 202111, "campinas"].iloc[0]),
        "pct_brasil_nov2021": float(serie.loc[serie["anomes"] == 202111, "brasil"].iloc[0]),
        "campinas_posicao_100mil": int(camp["posicao_100mil"]),
        "cidades_100mil_ranqueadas": int(grandes["posicao_100mil"].notna().sum()),
        "cidades_100mil": int(len(vel)),
        "campinas_meses_ate_50": int(camp_vel["meses_ate_50"]),
        "campinas_mes_50": nome_mes(camp_vel["mes_chegou_50"], True),
        "campinas_posicao_velocidade": int(camp_vel["posicao"]),
        "mais_rapidas_meses": int(mais_rapidas["meses_ate_50"].iloc[0]),
        "mais_rapidas": [f"{r.nome} ({r.uf})" for r in mais_rapidas.itertuples()],
        "mais_rapidas_mes": nome_mes(mais_rapidas["mes_chegou_50"].iloc[0], True),
        "mais_lenta": f"{mais_lenta['nome']} ({mais_lenta['uf']})",
        "mais_lenta_meses": int(mais_lenta["meses_ate_50"]),
        "cidades_nunca_50": int(vel["meses_ate_50"].isna().sum()),
        "spearman_pop_meses": round(float(rho), 2),
        "top20_velocidade_sp": int((capitais_rapidas["uf"] == "SP").sum()),
        "campinas_pix_por_habitante": float(camp["pix_por_habitante"]),
        "campinas_posicao_rmc": int(camp_rmc["posicao"]),
        "rmc_primeira": str(rmc.iloc[0]["nome"]),
        "rmc_primeira_pct": float(rmc.iloc[0]["pct_pagaram"]),
        "rmc_ultima": str(rmc.iloc[-1]["nome"]),
        "rmc_ultima_pct": float(rmc.iloc[-1]["pct_pagaram"]),
        "campinas_crescimento_12m": float(camp_rmc["crescimento_12m_pct"]),
        "sp_pct": float(sp["pct_pagaram"]),
        "sp_posicao": int(sp["posicao"]),
        "estado_primeiro": str(est.iloc[0]["uf"]),
        "estado_primeiro_pct": float(est.iloc[0]["pct_pagaram"]),
        "cidades_acima_100": int(len(acima_100)),
        "brasil_transacoes_ultimo_mes": int(br_ult["transacoes"]),
        "brasil_crescimento_12m": float(br_ult["crescimento_12m_pct"]),
        "pct_para_empresas_2021": float(pfpj.loc[2021, "pct_transacoes_para_empresas"]),
        "pct_para_empresas_ultimo_ano": float(pfpj.loc[ano_ult, "pct_transacoes_para_empresas"]),
        "ultimo_ano": ano_ult,
        "ultimo_ano_meses": int(pfpj.loc[ano_ult, "meses"]),
        "pct_valor_para_empresas_ultimo_ano": float(pfpj.loc[ano_ult, "pct_valor_para_empresas"]),
        "valor_medio_empresa": float(pfpj.loc[ano_ult, "valor_medio_pix_empresa"]),
        "valor_medio_pessoa": float(pfpj.loc[ano_ult, "valor_medio_pix_pessoa"]),
        "pct_recebidas_empresas_ultimo_mes": float(br_ult["pct_recebidas_por_empresas"]),
        "empresas_campinas_nov2021": int(e_camp_ini["empresas"]),
        "empresas_campinas": int(e_camp["empresas"]),
        "empresas_campinas_por_mil": float(e_camp["empresas_por_mil_hab"]),
        "empresas_campinas_cresc_12m": float(e_camp["crescimento_12m_pct"]),
        "empresas_campinas_multiplo": round(float(e_camp["empresas"] / e_camp_ini["empresas"]), 1),
        "empresas_brasil_por_mil": float(e_br["empresas_por_mil_hab"]),
        "empresas_resto_rmc_por_mil": float(e_rmc["empresas_por_mil_hab"]),
    }
    return n


# ---------------------------------------------------------------- 2b. incerteza
# As contas do Banco Central cobrem todas as contas do país: o 81,6% de Campinas
# é uma contagem, sem erro de amostra. A incerteza aparece quando comparo
# Campinas com um grupo de cidades: o resultado muda conforme as cidades que
# caem no grupo. O bootstrap sorteia o grupo de novo, com reposição, 10 mil vezes.
SORTEIOS = 10_000
SEMENTE = 2026
REGIOES = {1: "Norte", 2: "Nordeste", 3: "Sudeste", 4: "Sul", 5: "Centro-Oeste"}


def intervalo(sorteios):
    inf, sup = np.percentile(sorteios, [2.5, 97.5])
    return round(float(inf), 1), round(float(sup), 1)


def p_texto(p):
    return "< 0,001" if p < 0.001 else br(p, 3)


def estatistica(res):
    rng = np.random.default_rng(SEMENTE)
    linhas = []

    # a) Campinas contra as outras cidades de 500 mil habitantes ou mais
    porte = res["10_porte_e_pares"]
    grandes = porte[porte["porte"] == "500 mil ou mais"]
    camp = grandes[grandes["municipio_ibge"] == CAMPINAS].iloc[0]
    pares = grandes.loc[grandes["municipio_ibge"] != CAMPINAS, "pct_pagaram"].to_numpy()
    medianas = np.median(rng.choice(pares, (SORTEIOS, len(pares))), axis=1)
    dif = camp["pct_pagaram"] - np.median(pares)
    ic = intervalo(camp["pct_pagaram"] - medianas)
    linhas.append(["Campinas menos a mediana das outras cidades de 500 mil+ (pontos)",
                   round(dif, 1), *ic, None, len(pares)])
    # coluna "Contra a mediana" do painel: cada cidade do grupo contra a mesma régua,
    # a mediana das outras 40 (sem Campinas), sem arredondar a mediana antes da conta.
    # Em 10_porte_e_pares.csv, dif_mediana_porte usa a mediana das 41, com Campinas.
    contra = grandes[["posicao_no_porte", "nome", "uf", "regiao", "pct_pagaram", "municipio_ibge"]].copy()
    contra["mediana_sem_campinas"] = np.median(pares)
    contra["dif_mediana_sem_campinas"] = (contra["pct_pagaram"] - np.median(pares)).round(2)
    contra.to_csv(RESULTADOS / "estatistica_pares_mediana.csv", index=False, encoding="utf-8")
    # o mesmo, só com as cidades grandes do Sudeste (mesma região de Campinas)
    se = grandes[(grandes["regiao"] == "Sudeste") & (grandes["municipio_ibge"] != CAMPINAS)]["pct_pagaram"].to_numpy()
    med_se = np.median(rng.choice(se, (SORTEIOS, len(se))), axis=1)
    dif_se = camp["pct_pagaram"] - np.median(se)
    ic_se = intervalo(camp["pct_pagaram"] - med_se)
    linhas.append(["Campinas menos a mediana das outras cidades de 500 mil+ do Sudeste (pontos)",
                   round(dif_se, 1), *ic_se, None, len(se)])

    # b) cidade grande chegou antes a 50%? meses até 50%, 500 mil+ contra 100 a 500 mil
    vel = res["02_velocidade_adocao"].dropna(subset=["meses_ate_50"]).copy()
    vel["regiao"] = (vel["municipio_ibge"] // 1_000_000).astype(int).map(REGIOES)
    grande = (vel["populacao"] >= 500_000).to_numpy()
    meses = vel["meses_ate_50"].to_numpy()
    def dif_medianas(marca):
        return np.median(meses[~marca]) - np.median(meses[marca])
    d_meses = dif_medianas(grande)
    boot = [np.median(rng.choice(meses[~grande], (~grande).sum())) -
            np.median(rng.choice(meses[grande], grande.sum())) for _ in range(SORTEIOS)]
    ic_meses = intervalo(boot)
    # teste de permutação: embaralha quem é "grande"; p = parte das vezes em que
    # o acaso dá uma diferença tão grande quanto a observada
    p_livre = (1 + sum(abs(dif_medianas(rng.permutation(grande))) >= abs(d_meses)
                       for _ in range(SORTEIOS))) / (SORTEIOS + 1)
    # embaralha só dentro de cada região: as regiões chegaram a 50% em ritmos
    # diferentes e a parte de cidades de 500 mil+ muda de uma para outra
    # (estatistica_porte_regiao.csv); assim a mistura entre regiões não gera a diferença
    grupos = [np.flatnonzero(vel["regiao"].to_numpy() == r) for r in REGIOES.values()]
    def embaralha_na_regiao():
        m = grande.copy()
        for g in grupos:
            m[g] = rng.permutation(m[g])
        return m
    p_regiao = (1 + sum(abs(dif_medianas(embaralha_na_regiao())) >= abs(d_meses)
                        for _ in range(SORTEIOS))) / (SORTEIOS + 1)
    linhas.append(["Meses até 50%: mediana 100 a 500 mil menos mediana 500 mil+",
                   round(d_meses, 1), *ic_meses, p_livre, len(vel)])
    linhas.append(["Mesma diferença, permutação só dentro de cada região",
                   round(d_meses, 1), None, None, p_regiao, len(vel)])
    por_regiao = (vel.assign(porte=np.where(grande, "500 mil ou mais", "100 a 500 mil"))
                  .groupby(["regiao", "porte"])["meses_ate_50"].agg(["count", "median"])
                  .unstack("porte"))
    por_regiao.columns = [f"{a}_{b}".replace("count", "cidades").replace("median", "mediana_meses")
                          for a, b in por_regiao.columns]
    por_regiao = por_regiao.reset_index()
    por_regiao["diferenca_meses"] = (por_regiao["mediana_meses_100 a 500 mil"]
                                     - por_regiao["mediana_meses_500 mil ou mais"])
    # quanto do grupo de cada região é de 500 mil ou mais (a mistura que a permutação por região segura)
    por_regiao["pct_cidades_500mil"] = (100 * por_regiao["cidades_500 mil ou mais"]
                                        / (por_regiao["cidades_500 mil ou mais"]
                                           + por_regiao["cidades_100 a 500 mil"])).round(1)
    por_regiao.to_csv(RESULTADOS / "estatistica_porte_regiao.csv", index=False, encoding="utf-8")

    # c) correlação de Spearman entre população e meses, com intervalo
    rho = vel["populacao"].rank().corr(vel["meses_ate_50"].rank())
    rhos = []
    for _ in range(SORTEIOS):
        i = rng.integers(0, len(vel), len(vel))
        rhos.append(pd.Series(vel["populacao"].to_numpy()[i]).rank().corr(
            pd.Series(meses[i]).rank()))
    ic_rho = (round(float(np.percentile(rhos, 2.5)), 2), round(float(np.percentile(rhos, 97.5)), 2))
    linhas.append(["Spearman população x meses até 50%", round(rho, 2), *ic_rho, None, len(vel)])

    pd.DataFrame(linhas, columns=["medida", "estimativa", "ic95_inferior", "ic95_superior",
                                  "p_valor", "n"]).to_csv(RESULTADOS / "estatistica.csv",
                                                          index=False, encoding="utf-8")
    medianas_meses = vel.groupby(grande)["meses_ate_50"].median()
    return {
        "pares_n": int(len(pares)),
        "pares_cidades_porte": int(camp["cidades_no_porte"]),
        "campinas_posicao_porte": int(camp["posicao_no_porte"]),
        "pares_mediana": round(float(np.median(pares)), 1),
        "pares_mediana_ic_inf": intervalo(medianas)[0],
        "pares_mediana_ic_sup": intervalo(medianas)[1],
        "campinas_dif_pares": round(float(dif), 1),
        "campinas_dif_pares_ic_inf": ic[0],
        "campinas_dif_pares_ic_sup": ic[1],
        "pares_se_n": int(len(se)),
        "pares_se_mediana": round(float(np.median(se)), 1),
        "campinas_dif_pares_se": round(float(dif_se), 1),
        "campinas_dif_pares_se_ic_inf": ic_se[0],
        "campinas_dif_pares_se_ic_sup": ic_se[1],
        "meses_mediana_grandes": round(float(medianas_meses[True]), 1),
        "meses_mediana_medias": round(float(medianas_meses[False]), 1),
        "cidades_grandes_n": int(grande.sum()),
        "cidades_medias_n": int((~grande).sum()),
        "pct_cidades_500mil_geral": round(100 * float(grande.mean()), 1),
        "meses_dif_porte": round(float(d_meses), 1),
        "meses_dif_porte_ic_inf": ic_meses[0],
        "meses_dif_porte_ic_sup": ic_meses[1],
        "meses_dif_porte_p": p_texto(p_livre),
        "meses_dif_porte_p_regiao": p_texto(p_regiao),
        "regioes_grande_antes": int((por_regiao["diferenca_meses"] > 0).sum()),
        "meses_dif_regiao_min": round(float(por_regiao["diferenca_meses"].min()), 1),
        "meses_dif_regiao_max": round(float(por_regiao["diferenca_meses"].max()), 1),
        "spearman_ic_inf": ic_rho[0],
        "spearman_ic_sup": ic_rho[1],
        "sorteios_bootstrap": SORTEIOS,
    }


# ---------------------------------------------------------------- 3. gráficos
# identidade própria deste projeto: verde-petróleo para as cidades, coral só em Campinas
TINTA, GRAFITE, VERDE, CORAL, CINZA, PAPEL = "#0D2621", "#42564F", "#0B7A6B", "#E4572E", "#7A8A84", "#F4F8F6"


def estilo(ax, titulo, subtitulo):
    ax.set_title(titulo, loc="left", fontsize=14, fontweight="bold", color=TINTA, pad=26)
    ax.text(0, 1.02, subtitulo, transform=ax.transAxes, fontsize=10, color=GRAFITE)
    for lado in ("top", "right"):
        ax.spines[lado].set_visible(False)
    ax.spines["left"].set_color("#C9CDD3")
    ax.spines["bottom"].set_color("#C9CDD3")
    ax.tick_params(colors=GRAFITE, labelsize=9)


def salvar(fig, nome, fonte="Fonte: Banco Central (Estatísticas do Pix) e IBGE (Censo 2022)."):
    fig.text(0.01, 0.01, fonte, fontsize=8, color=GRAFITE)
    fig.savefig(GRAFICOS / nome, dpi=150, facecolor=PAPEL)
    plt.close(fig)


def graficos(res, n):
    plt.rcParams["font.family"] = "DejaVu Sans"
    # 1. linha: parte dos moradores que pagou com Pix
    s = res["08_serie_campinas_rmc_brasil"]
    x = range(len(s))
    fig, ax = plt.subplots(figsize=(10, 5.6), facecolor=PAPEL)
    ax.set_facecolor(PAPEL)
    ax.plot(x, s["brasil"], color=CINZA, lw=2)
    ax.plot(x, s["campinas"], color=CORAL, lw=2.4)
    ax.axhline(50, color="#C9CDD3", lw=1, ls="--")
    ax.text(len(s) - 1, s["campinas"].iloc[-1] + 2, f"Campinas {br(n['pct_campinas'])}%",
            ha="right", color=TINTA, fontsize=10, fontweight="bold")
    ax.text(len(s) - 1, s["brasil"].iloc[-1] - 5, f"Brasil {br(n['pct_brasil'])}%",
            ha="right", color=GRAFITE, fontsize=10, fontweight="bold")
    marcas = [i for i, m in enumerate(s["anomes"]) if m % 100 == 11]
    ax.set_xticks(marcas, [nome_mes(s["anomes"][i]) for i in marcas])
    ax.set_ylim(0, 100)
    ax.yaxis.set_major_formatter(lambda v, _: f"{v:.0f}%")
    ax.grid(axis="y", color="#DDE0DA", lw=0.8)
    estilo(ax, "Quantos moradores pagaram com Pix em cada mês",
           "Pessoas físicas que fizeram ao menos um Pix no mês / população do Censo 2022")
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    salvar(fig, "adocao_campinas_brasil.png")

    # 1b. faixa: Campinas entre as cidades de 500 mil habitantes ou mais
    g = res["10_porte_e_pares"]
    g = g[g["porte"] == "500 mil ou mais"].sort_values("pct_pagaram").reset_index(drop=True)
    fig, ax = plt.subplots(figsize=(10, 4.6), facecolor=PAPEL)
    ax.set_facecolor(PAPEL)
    ax.axvspan(n["pares_mediana_ic_inf"], n["pares_mediana_ic_sup"], color=VERDE, alpha=0.12, lw=0)
    ax.axvline(n["pares_mediana"], color=VERDE, lw=1.6, ls="--")
    # pilha simples: cada ponto sobe até não encostar em outro (Campinas por último, no alto da pilha)
    g = pd.concat([g[g["municipio_ibge"] != CAMPINAS], g[g["municipio_ibge"] == CAMPINAS]])
    postos = []
    for r in g.itertuples():
        nivel = 0
        while any(nv == nivel and abs(xv - r.pct_pagaram) < 0.5 for xv, nv in postos):
            nivel += 1
        postos.append((r.pct_pagaram, nivel))
        e_camp = r.municipio_ibge == CAMPINAS
        ax.scatter(r.pct_pagaram, nivel, s=170 if e_camp else 80, color=CORAL if e_camp else VERDE,
                   edgecolor=TINTA if e_camp else PAPEL, linewidth=1.6 if e_camp else 0.8, zorder=3)
        if e_camp:
            camp_ponto = (r.pct_pagaram, nivel)
    topo = max(nv for _, nv in postos) + 1
    ax.annotate(f"Campinas {br(camp_ponto[0])}%", camp_ponto, xytext=(camp_ponto[0] - 0.25, topo + 0.6),
                ha="right", fontsize=10, fontweight="bold", color=TINTA,
                arrowprops={"arrowstyle": "-", "color": TINTA, "lw": 1})
    ax.text(n["pares_mediana"] + 0.15, topo + 0.6, f"mediana das outras {n['pares_n']}: {br(n['pares_mediana'])}%",
            ha="left", fontsize=9, color=VERDE, fontweight="bold")
    ax.set_ylim(-0.8, topo + 1.3)
    ax.set_yticks([])
    ax.spines["left"].set_visible(False)
    ax.xaxis.set_major_formatter(lambda v, _: f"{v:.0f}%")
    estilo(ax, f"Campinas entre as {n['pares_cidades_porte']} cidades com 500 mil habitantes ou mais",
           f"Parte dos moradores que pagou com Pix em {n['ultimo_mes']}. Faixa: intervalo de 95% da mediana (bootstrap)")
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    salvar(fig, "campinas_entre_pares.png")

    # 2. barras: meses até metade dos moradores usar (mais rápidas + Campinas)
    v = res["02_velocidade_adocao"]
    sel = pd.concat([v.head(15), v[v["municipio_ibge"] == CAMPINAS]]).drop_duplicates("municipio_ibge")
    sel = sel.iloc[::-1]
    fig, ax = plt.subplots(figsize=(10, 6.4), facecolor=PAPEL)
    ax.set_facecolor(PAPEL)
    cores = [CORAL if m == CAMPINAS else VERDE for m in sel["municipio_ibge"]]
    ax.barh([f"{r.posicao}º {r.nome} ({r.uf})" for r in sel.itertuples()], sel["meses_ate_50"],
            color=cores, edgecolor=[TINTA if c == CORAL else c for c in cores], height=0.7)
    for i, val in enumerate(sel["meses_ate_50"]):
        ax.text(val + 0.15, i, f"{val} meses", va="center", fontsize=9, color=TINTA)
    ax.set_xlim(0, sel["meses_ate_50"].max() + 2.5)
    ax.set_xticks([])
    ax.spines["bottom"].set_visible(False)
    estilo(ax, "Quem chegou mais rápido a metade dos moradores usando Pix",
           f"Meses até 50% dos moradores pagarem com Pix no mês "
           f"({n['cidades_100mil']} cidades com 100 mil hab. ou mais)")
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    salvar(fig, "velocidade_adocao.png")

    # 3. barras: Região Metropolitana de Campinas
    r = res["03_campinas_regiao"].iloc[::-1]
    fig, ax = plt.subplots(figsize=(10, 6.6), facecolor=PAPEL)
    ax.set_facecolor(PAPEL)
    cores = [CORAL if m == CAMPINAS else VERDE for m in r["municipio_ibge"]]
    ax.barh(r["nome"], r["pct_pagaram"], color=cores,
            edgecolor=[TINTA if c == CORAL else c for c in cores], height=0.7)
    ax.axvline(n["pct_brasil"], color=TINTA, ls="--", lw=1.2)
    ax.text(n["pct_brasil"], len(r) - 0.3, f" Brasil {br(n['pct_brasil'])}%", fontsize=9, color=TINTA)
    for i, val in enumerate(r["pct_pagaram"]):
        ax.text(val + 0.5, i, f"{br(val)}%", va="center", fontsize=9, color=TINTA)
    ax.set_xlim(0, 100)
    ax.set_xticks([])
    ax.spines["bottom"].set_visible(False)
    estilo(ax, f"Região Metropolitana de Campinas, {n['ultimo_mes']}",
           "Parte dos moradores que pagou com Pix no mês")
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    salvar(fig, "regiao_campinas.png")

    # 4. barras: parte dos Pix que vai para empresas (Brasil)
    e = res["04_pessoa_fisica_empresa"]
    rotulos = [f"{a}" if m == 12 else f"{a}\n(jan a {MESES[m - 1]})" for a, m in zip(e["ano"], e["meses"])]
    fig, ax = plt.subplots(figsize=(10, 5.4), facecolor=PAPEL)
    ax.set_facecolor(PAPEL)
    cores = [VERDE] * (len(e) - 1) + [CORAL]
    ax.bar(rotulos, e["pct_transacoes_para_empresas"], color=cores,
           edgecolor=[VERDE] * (len(e) - 1) + [TINTA], width=0.6)
    for i, val in enumerate(e["pct_transacoes_para_empresas"]):
        ax.text(i, val + 1.2, f"{br(val)}%", ha="center", fontsize=10, fontweight="bold", color=TINTA)
    ax.set_ylim(0, 60)
    ax.set_yticks([])
    ax.spines["left"].set_visible(False)
    estilo(ax, "Pix recebidos por empresas, Brasil",
           "Parte das transações Pix do ano em que quem recebe é uma empresa (CNPJ)")
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    salvar(fig, "pix_para_empresas.png", "Fonte: Banco Central (Estatísticas do Pix).")


# ---------------------------------------------------------------- 4. textos
def forca(rho):
    r = abs(rho)
    return "fraca" if r < 0.3 else "moderada" if r < 0.6 else "forte"


def sinal(v, casas=1):
    return ("+" if v > 0 else "") + br(v, casas)


def conclusoes(n):
    rapidas = ", ".join(n["mais_rapidas"][:-1]) + " e " + n["mais_rapidas"][-1]
    return [
        f"Porte: entre as {n['pares_cidades_porte']} cidades com 500 mil habitantes ou mais, Campinas fica em "
        f"{n['campinas_posicao_porte']}º. A mediana das outras {n['pares_n']} é {br(n['pares_mediana'])}%, e Campinas "
        f"fica {br(abs(n['campinas_dif_pares']))} ponto {'abaixo' if n['campinas_dif_pares'] < 0 else 'acima'} dela "
        f"(intervalo de 95% por bootstrap: {sinal(n['campinas_dif_pares_ic_inf'])} a {sinal(n['campinas_dif_pares_ic_sup'])} "
        f"pontos). Só com as {n['pares_se_n']} do Sudeste, a diferença é de {sinal(n['campinas_dif_pares_se'])} ponto "
        f"({sinal(n['campinas_dif_pares_se_ic_inf'])} a {sinal(n['campinas_dif_pares_se_ic_sup'])}). Campinas fica "
        f"{br(n['campinas_menos_brasil'])} pontos acima do Brasil, e a cidade típica desse porte, "
        f"{br(n['pares_menos_brasil'])}.",
        f"Cidade grande chegou antes: a mediana das {n['cidades_grandes_n']} cidades com 500 mil habitantes ou mais "
        f"levou {br(n['meses_mediana_grandes'], 0)} meses até metade dos moradores pagar com Pix; a das "
        f"{n['cidades_medias_n']} de 100 a 500 mil levou {br(n['meses_mediana_medias'], 0)}. São "
        f"{br(n['meses_dif_porte'], 0)} meses de diferença (intervalo de 95%: {br(n['meses_dif_porte_ic_inf'], 0)} a "
        f"{br(n['meses_dif_porte_ic_sup'], 0)}; permutação p {n['meses_dif_porte_p']}). Embaralhando só dentro de "
        f"cada região, p {n['meses_dif_porte_p_regiao']}, e nas {n['regioes_grande_antes']} regiões a cidade grande "
        f"chegou antes.",
        f"Hoje: em {n['ultimo_mes']}, {br(n['pct_campinas'])}% dos moradores de Campinas pagaram ao menos "
        f"um Pix no mês, contra {br(n['pct_brasil'])}% no Brasil e {br(n['pct_rmc'])}% na Região "
        f"Metropolitana de Campinas. Entre as {n['cidades_100mil_ranqueadas']} cidades com 100 mil "
        f"habitantes ou mais que entram no ranking, Campinas fica em {n['campinas_posicao_100mil']}º.",
        f"Velocidade: Campinas levou {n['campinas_meses_ate_50']} meses para metade dos moradores pagar com "
        f"Pix no mês ({n['campinas_mes_50']}) e ficou em {n['campinas_posicao_velocidade']}º entre "
        f"as {n['cidades_100mil']} cidades com 100 mil habitantes ou mais. As mais rápidas, com {n['mais_rapidas_meses']} meses "
        f"({n['mais_rapidas_mes']}), foram {rapidas}. A mais lenta foi {n['mais_lenta']}, com "
        f"{n['mais_lenta_meses']} meses. Cidade maior tendeu a chegar antes: a correlação de Spearman entre "
        f"população e meses foi de {br(n['spearman_pop_meses'], 2)} (intervalo de 95%: {br(n['spearman_ic_inf'], 2)} a "
        f"{br(n['spearman_ic_sup'], 2)}), uma relação {forca(n['spearman_pop_meses'])}.",
        f"Região: na RMC, a maior parte de moradores pagando com Pix está em {n['rmc_primeira']} "
        f"({br(n['rmc_primeira_pct'])}%) e a menor em {n['rmc_ultima']} ({br(n['rmc_ultima_pct'])}%). "
        f"Campinas é a {n['campinas_posicao_rmc']}ª das 20 cidades. Os Pix pagos por moradores de Campinas "
        f"cresceram {br(n['campinas_crescimento_12m'])}% em 12 meses, e cada morador fez em média "
        f"{br(n['campinas_pix_por_habitante'])} Pix no mês.",
        f"Pessoa física x empresa: no Brasil, a parte dos Pix recebidos por empresas passou de "
        f"{br(n['pct_para_empresas_2021'])}% em 2021 para {br(n['pct_para_empresas_ultimo_ano'])}% em "
        f"{n['ultimo_ano']} (jan a {MESES[n['ultimo_ano_meses'] - 1]}). Em {n['ultimo_mes']} foram "
        f"{br(n['pct_recebidas_empresas_ultimo_mes'])}%. O Pix médio recebido por empresa em {n['ultimo_ano']} foi de "
        f"R$ {br(n['valor_medio_empresa'], 2)}, e o recebido por pessoa, R$ {br(n['valor_medio_pessoa'], 2)}.",
        f"Empresas recebendo Pix: em Campinas, {br(n['empresas_campinas'], 0)} empresas receberam Pix em "
        f"{n['ultimo_mes']}, {br(n['empresas_campinas_multiplo'])} vezes o número de nov/2021 "
        f"({br(n['empresas_campinas_nov2021'], 0)}) e {br(n['empresas_campinas_cresc_12m'])}% a mais que "
        f"um ano antes. São {br(n['empresas_campinas_por_mil'])} empresas por mil moradores, contra "
        f"{br(n['empresas_brasil_por_mil'])} no Brasil.",
    ]


def escrever_textos(n, linhas):
    texto = "\n".join(f"{i}. {l}" for i, l in enumerate(linhas, 1))
    (RESULTADOS / "conclusoes.md").write_text(
        f"# Conclusões ({n['periodo']})\n\nGerado pelo analise.py.\n\n{texto}\n", encoding="utf-8")
    readme = PASTA / "README.md"
    if readme.exists():
        r = readme.read_text(encoding="utf-8")
        r = re.sub(r"(<!-- CONCLUSOES:INICIO -->\n).*?(<!-- CONCLUSOES:FIM -->)",
                   lambda m: m.group(1) + texto + "\n" + m.group(2), r, flags=re.S)
        readme.write_text(r, encoding="utf-8")


# ---------------------------------------------------------------- 5. painel
CAMPINAS_LON_LAT = (-47.06, -22.91)  # sede do município, para o ponto no mapa


def mapa_ufs(con):
    """Contorno dos 27 estados (malha do IBGE) em caminhos SVG para o painel.

    Projeção simples (longitude encolhida pelo cosseno de 15°, a latitude média do
    país), 600 px de largura, coordenadas inteiras e pontos a menos de 1 px do
    anterior descartados: fica leve e o desenho continua fiel na tela."""
    arq = DADOS / "malha_ufs.json"
    if not arq.exists():
        return None
    malha = json.loads(arq.read_text(encoding="utf-8"))
    uf_por_codigo = dict(con.execute(
        "SELECT DISTINCT municipio_ibge / 100000, uf FROM municipios").fetchall())
    def aneis(geo):
        return geo["coordinates"] if geo["type"] == "Polygon" else [a for p in geo["coordinates"] for a in p]
    todos = [pt for f in malha["features"] for anel in aneis(f["geometry"]) for pt in anel]
    lon0, lon1 = min(p[0] for p in todos), max(p[0] for p in todos)
    lat0, lat1 = min(p[1] for p in todos), max(p[1] for p in todos)
    k = 0.9659  # cos(15°)
    escala = 600 / ((lon1 - lon0) * k)
    def xy(lon, lat):
        return (lon - lon0) * k * escala, (lat1 - lat) * escala
    ufs = []
    for f in malha["features"]:
        d = ""
        for anel in aneis(f["geometry"]):
            pts, ultimo = [], None
            for lon, lat in anel:
                x, y = xy(lon, lat)
                if ultimo is None or abs(x - ultimo[0]) + abs(y - ultimo[1]) >= 1:
                    pts.append((round(x), round(y)))
                    ultimo = (x, y)
            if len(pts) >= 3:
                d += "M" + "L".join(f"{x} {y}" for x, y in pts) + "Z"
        ufs.append([uf_por_codigo[int(f["properties"]["codarea"])], d])
    assert len(ufs) == 27
    cx, cy = xy(*CAMPINAS_LON_LAT)
    return {"largura": 600, "altura": round((lat1 - lat0) * escala), "ufs": ufs,
            "campinas": [round(cx), round(cy)]}


DESTAQUE_SP = ' class="destaque"'  # o estado de Campinas na tabela dos estados
FAIXAS_MAPA = [(78, "f5"), (72, "f4"), (70, "f3"), (68, "f2"), (0, "f1")]  # % que pagou


def mapa_svg(geo, estados):
    """O mapa já sai desenhado no HTML (funciona sem JavaScript); o script só põe a dica."""
    if geo is None:
        return ""
    por_uf = {r.uf: r for r in estados.itertuples()}
    caminhos = []
    for uf, d in sorted(geo["ufs"], key=lambda u: u[0]):
        r = por_uf[uf]
        classe = "acima" if r.pct_pagaram > 100 else next(c for lim, c in FAIXAS_MAPA if r.pct_pagaram >= lim)
        caminhos.append(f'<path class="{classe}" data-uf="{uf}" d="{d}"/>')
    cx, cy = geo["campinas"]
    return (f'<svg class="mapa" viewBox="-4 -4 {geo["largura"] + 8} {geo["altura"] + 8}" role="img" '
            f'aria-labelledby="mapa-titulo">'
            '<defs><pattern id="hachura" width="6" height="6" patternUnits="userSpaceOnUse" '
            'patternTransform="rotate(45)"><rect width="6" height="6" fill="#E1E5DE"/>'
            '<line x1="0" y1="0" x2="0" y2="6" stroke="#7D8696" stroke-width="2"/></pattern></defs>'
            f'<g class="ufs">{"".join(caminhos)}</g>'
            f'<g class="pino" transform="translate({cx} {cy})"><circle class="pino-onda" r="10"/>'
            '<circle class="pino-ponto" r="10"/>'
            '<text x="10" y="40">Campinas</text></g></svg>')


def painel(res, n, linhas, con=None):
    cid = res["06_cidades_painel"]
    cidades = [[r.nome, r.uf, int(r.populacao), r.pct_pagaram, r.pix_por_habitante,
                r.empresas_recebendo_por_mil_hab,
                None if pd.isna(r.posicao_100mil) else int(r.posicao_100mil),
                [None if pd.isna(v) else v for v in (r.nov2021, r.nov2022, r.nov2023, r.nov2024, r.nov2025)],
                int(r.rmc)]
               for r in cid.itertuples()]
    s = res["08_serie_campinas_rmc_brasil"]
    v = res["02_velocidade_adocao"]
    pares = pd.read_csv(RESULTADOS / "estatistica_pares_mediana.csv")
    dados = {
        "serie": {"meses": [nome_mes(m) for m in s["anomes"]], "campinas": s["campinas"].tolist(),
                  "rmc": s["rmc"].tolist(), "brasil": s["brasil"].tolist()},
        "velocidade": [[int(r.posicao), r.nome, r.uf, int(r.populacao), int(r.meses_ate_50),
                        nome_mes(r.mes_chegou_50), r.pct_pagaram_ultimo_mes,
                        int(r.municipio_ibge == CAMPINAS)] for r in v.itertuples()],
        "rmc": [[r.nome, r.pct_pagaram, r.pix_por_habitante, r.crescimento_12m_pct,
                 int(r.municipio_ibge == CAMPINAS)] for r in res["03_campinas_regiao"].itertuples()],
        "empresas": [[int(r.ano), int(r.meses), r.pct_transacoes_para_empresas, r.pct_valor_para_empresas,
                      r.valor_medio_pix_empresa, r.valor_medio_pix_pessoa]
                     for r in res["04_pessoa_fisica_empresa"].itertuples()],
        "cidades": cidades,
        "brasil": n["pct_brasil"],
        "pares": [[r.nome, r.uf, r.pct_pagaram, r.regiao, int(r.municipio_ibge == CAMPINAS),
                   r.dif_mediana_sem_campinas]
                  for r in pares.itertuples()],
        "pares_mediana": n["pares_mediana"],
        "pares_ic": [n["pares_mediana_ic_inf"], n["pares_mediana_ic_sup"]],
        "estados": [[r.uf, r.pct_pagaram, r.pix_por_habitante,
                     None if pd.isna(r.posicao) else int(r.posicao)]
                    for r in res["05_estados"].itertuples()],
    }
    est = res["05_estados"]
    linhas_uf = "\n".join(
        f'<tr{DESTAQUE_SP if r.uf == "SP" else ""}><td class="num">'
        f'{"" if pd.isna(r.posicao) else str(int(r.posicao)) + "º"}</td><td>{r.uf}</td>'
        f'<td class="num">{br(r.pct_pagaram)}%</td><td class="num">{br(r.pix_por_habitante)}</td></tr>'
        for r in est.itertuples())
    trocas = {k: (br(v) if isinstance(v, float) else str(v)) for k, v in n.items() if not isinstance(v, list)}
    trocas.update({
        "municipios": br(n["municipios"], 0),
        "mais_rapidas_texto": ", ".join(n["mais_rapidas"][:-1]) + " e " + n["mais_rapidas"][-1],
        "valor_medio_empresa": br(n["valor_medio_empresa"], 2),
        "valor_medio_pessoa": br(n["valor_medio_pessoa"], 2),
        "spearman_pop_meses": br(n["spearman_pop_meses"], 2),
        "empresas_campinas": br(n["empresas_campinas"], 0),
        "empresas_campinas_nov2021": br(n["empresas_campinas_nov2021"], 0),
        "brasil_transacoes_bi": br(n["brasil_transacoes_ultimo_mes"] / 1e9, 2),
        "ultimo_ano_mes_final": MESES[n["ultimo_ano_meses"] - 1],
        "pct_pix_sem_municipio": br(n["pct_pix_sem_municipio"], 2),
        "pct_campinas_css": str(n["pct_campinas"]),
        "pct_rmc_css": str(n["pct_rmc"]),
        "pct_brasil_css": str(n["pct_brasil"]),
        "conclusoes_html": "\n".join(f"<li>{l}</li>" for l in linhas),
        "mapa_svg": mapa_svg(mapa_ufs(con) if con is not None else None, est),
        "estados_linhas": linhas_uf,
        "uf_primeiro": est.iloc[0].uf,
        "uf_primeiro_pct": br(est.iloc[0].pct_pagaram),
        "uf_ultimo": est[est.posicao.notna()].iloc[-1].uf,
        "uf_ultimo_pct": br(est[est.posicao.notna()].iloc[-1].pct_pagaram),
        "consultas_sql": str(len(list(SQL.glob("*.sql")))),
        "campinas_dif_pares_txt": sinal(n["campinas_dif_pares"]),
        "pares_ic_txt": f"{sinal(n['campinas_dif_pares_ic_inf'])} a {sinal(n['campinas_dif_pares_ic_sup'])}",
        "campinas_dif_pares_se_txt": sinal(n["campinas_dif_pares_se"]),
        "pares_se_ic_txt": f"{sinal(n['campinas_dif_pares_se_ic_inf'])} a {sinal(n['campinas_dif_pares_se_ic_sup'])}",
        "sorteios_txt": br(n["sorteios_bootstrap"], 0),
        "mediana_porte_sql": br(float(res["10_porte_e_pares"].loc[
            res["10_porte_e_pares"]["porte"] == "500 mil ou mais", "mediana_porte"].iloc[0]), 2),
        "meses_mediana_grandes": br(n["meses_mediana_grandes"], 0),
        "meses_mediana_medias": br(n["meses_mediana_medias"], 0),
        "meses_dif_porte": br(n["meses_dif_porte"], 0),
        "meses_ic_txt": f"{br(n['meses_dif_porte_ic_inf'], 0)} a {br(n['meses_dif_porte_ic_sup'], 0)}",
        "campinas_de_10": str(round(n["pct_campinas"] / 10)),
        "ano_anterior": str(n["ultimo_ano"] - 1),
        "rapidas15_max": str(int(v.head(15)["meses_ate_50"].max())),
        "pares_linhas": "\n".join(
            f'<tr{DESTAQUE_SP if r.municipio_ibge == CAMPINAS else ""}><td class="num">{int(r.posicao_no_porte)}º</td>'
            f'<td>{r.nome} ({r.uf})</td><td>{r.regiao}</td><td class="num">{br(r.pct_pagaram)}%</td>'
            f'<td class="num">{sinal(r.dif_mediana_sem_campinas)}</td></tr>'
            for r in pares.itertuples()),
        "dados_json": json.dumps(dados, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/"),
    })
    modelo = (PASTA / "painel_modelo.html").read_text(encoding="utf-8")
    saida = re.sub(r"\{\{(\w+)\}\}", lambda m: trocas[m.group(1)], modelo)
    (PASTA / "painel.html").write_text(saida, encoding="utf-8")


if __name__ == "__main__":
    RESULTADOS.mkdir(exist_ok=True)
    GRAFICOS.mkdir(exist_ok=True)
    con, info = montar_banco()
    res = rodar_sql(con)
    n = calcular_numeros(info, res)
    n.update(estatistica(res))
    n["campinas_menos_brasil"] = round(n["pct_campinas"] - n["pct_brasil"], 1)
    n["pares_menos_brasil"] = round(n["pares_mediana"] - n["pct_brasil"], 1)
    (RESULTADOS / "numeros.json").write_text(json.dumps(n, ensure_ascii=False, indent=2), encoding="utf-8")
    graficos(res, n)
    linhas = conclusoes(n)
    escrever_textos(n, linhas)
    if (PASTA / "painel_modelo.html").exists():
        painel(res, n, linhas, con)
    print("\n".join(linhas))
