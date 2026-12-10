"""
Coletor dos dados brutos do projeto "Pix no Brasil, cidade por cidade".

Baixa duas coisas para a pasta dados/ (fora do git):
1. Transações Pix por município, mês a mês, desde nov/2020
   (Banco Central, Portal de Dados Abertos, API Olinda, licença ODbL).
   Um arquivo por mês: dados/pix/AAAAMM.csv
2. População residente por município no Censo 2022
   (IBGE, SIDRA, tabela 4709): dados/populacao_censo2022.csv
3. Contorno dos estados, para o mapa do painel (IBGE, API de malhas v3,
   qualidade mínima, GeoJSON): dados/malha_ufs.json. Dado aberto federal,
   livre utilização citando a fonte (Decreto 8.777/2016, art. 4º).

Só usa a biblioteca padrão do Python. Pode rodar de novo quando quiser:
os meses já baixados são pulados, menos os 3 últimos, que o Banco Central
pode revisar. O mês corrente fica de fora porque ainda está incompleto.

Como rodar:  python -I coletor.py
"""
import csv
import json
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")

PASTA = Path(__file__).resolve().parent
DADOS = PASTA / "dados"
PIX = DADOS / "pix"

API_PIX = ("https://olinda.bcb.gov.br/olinda/servico/Pix_DadosAbertos/versao/v1/odata/"
           "TransacoesPixPorMunicipio(DataBase=@DataBase)"
           "?@DataBase='{mes}'&$filter=AnoMes%20eq%20{mes}&$format=json")
API_POP = "https://apisidra.ibge.gov.br/values/t/4709/n6/all/v/93/p/2022"
API_MALHA = ("https://servicodados.ibge.gov.br/api/v3/malhas/paises/BR"
             "?formato=application/vnd.geo+json&qualidade=minima&intrarregiao=UF")

CAMPOS = ["AnoMes", "Municipio_Ibge", "Municipio", "Estado_Ibge", "Estado",
          "Sigla_Regiao", "Regiao",
          "VL_PagadorPF", "QT_PagadorPF", "VL_PagadorPJ", "QT_PagadorPJ",
          "VL_RecebedorPF", "QT_RecebedorPF", "VL_RecebedorPJ", "QT_RecebedorPJ",
          "QT_PES_PagadorPF", "QT_PES_PagadorPJ", "QT_PES_RecebedorPF", "QT_PES_RecebedorPJ"]


def baixar_json(url, tentativas=4):
    for n in range(1, tentativas + 1):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "coletor-dados-abertos"})
            with urllib.request.urlopen(req, timeout=300) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except Exception as erro:  # rede instável: espera e tenta de novo
            if n == tentativas:
                raise
            print(f"  falhou ({erro}); nova tentativa em {10 * n} s")
            time.sleep(10 * n)


def meses_completos(hoje):
    """De 2020-11 até o mês anterior ao atual."""
    ano, mes = 2020, 11
    while (ano, mes) < (hoje.year, hoje.month):
        yield f"{ano}{mes:02d}"
        ano, mes = (ano + 1, 1) if mes == 12 else (ano, mes + 1)


def baixar_mes(mes):
    linhas = baixar_json(API_PIX.format(mes=mes))["value"]
    if not linhas:
        print(f"{mes}: ainda sem dados publicados")
        return
    temp = PIX / f"{mes}.tmp"
    with open(temp, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=CAMPOS, extrasaction="ignore")
        w.writeheader()
        w.writerows(linhas)
    temp.replace(PIX / f"{mes}.csv")  # só vira .csv quando o arquivo está completo
    print(f"{mes}: {len(linhas)} municípios")


def coletar_pix(hoje):
    PIX.mkdir(parents=True, exist_ok=True)
    meses = list(meses_completos(hoje))
    recentes = set(meses[-3:])
    faltam = [m for m in meses if m in recentes or not (PIX / f"{m}.csv").exists()]
    # 4 downloads ao mesmo tempo: cada mês leva perto de 1 minuto na API
    with ThreadPoolExecutor(max_workers=4) as grupo:
        list(grupo.map(baixar_mes, faltam))


def coletar_populacao():
    linhas = baixar_json(API_POP)[1:]  # a primeira linha é o cabeçalho
    with open(DADOS / "populacao_censo2022.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["municipio_ibge", "nome_ibge", "populacao_2022"])
        for l in linhas:
            if l["V"].isdigit():
                w.writerow([l["D1C"], l["D1N"], l["V"]])
    print(f"população: {len(linhas)} municípios")


def coletar_malha():
    malha = baixar_json(API_MALHA)
    assert len(malha["features"]) == 27, "a malha deveria ter 27 unidades da federação"
    (DADOS / "malha_ufs.json").write_text(json.dumps(malha), encoding="utf-8")
    print("malha dos estados: 27 UFs")


if __name__ == "__main__":
    hoje = date.today()
    DADOS.mkdir(exist_ok=True)
    coletar_populacao()
    coletar_malha()
    coletar_pix(hoje)
    (DADOS / "coleta.json").write_text(
        json.dumps({"data_coleta": hoje.isoformat()}), encoding="utf-8")
    print("pronto")
