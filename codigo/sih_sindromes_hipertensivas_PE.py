"""
SIH/SUS — Síndromes hipertensivas da gestação (CID-10 O11, O13, O14, O15)
Residentes em Pernambuco — internações de 2016 a 2025
Carga total: CID em qualquer posição (principal ou secundário)

Requisitos:
    pip install "pysus>=2" pandas pyarrow
Uso:
    python sih_sindromes_hipertensivas_PE.py           # completo
    python sih_sindromes_hipertensivas_PE.py --teste   # só PE, jan/2016
"""

import sys
from pathlib import Path

import pandas as pd
import pysus

# ---- Parâmetros (ajuste aqui) -----------------------------------------------
ANO_INI, ANO_FIM = 2016, 2025       # anos de INTERNAÇÃO (DT_INTER)

# Competências (mês de processamento) baixadas: jan/ANO_INI até COMP_FIM.
# Vão além de ANO_FIM para pegar AIHs de dez/2025 apresentadas com atraso.
COMP_FIM_ANO, COMP_FIM_MES = 2026, 6

# UFs de internação. O SIH é organizado pelo estado do HOSPITAL; residentes de
# PE internadas em outros estados só aparecem nos arquivos desses estados.
UFS = ["PE"]
# Todos os estados do Nordeste:
# UFS = ["PE", "AL", "BA", "CE", "MA", "PB", "PI", "RN", "SE"]
# Cobertura completa (bem mais pesado):
# UFS = ["AC","AL","AP","AM","BA","CE","DF","ES","GO","MA","MT","MS","MG","PA",
#        "PB","PR","PE","PI","RJ","RN","RS","RO","RR","SC","SP","SE","TO"]

# O11 = pré-eclâmpsia sobreposta à hipertensão crônica.
# Se mudar esta lista, apague os sih_*_*.parquet: o filtro roda no download.
CIDS = ("O11", "O13", "O14", "O15")
COBRANCA_TRANSF = ("31", "32")      # saída por transferência (excluídas)
UF_RES_IBGE = "26"                  # Pernambuco (início de MUNIC_RES)
IDADE_MIN, IDADE_MAX = 10, 55       # faixa de idade (anos) considerada válida
PASTA = Path("saida_sih")
COLS_DIAG = ["DIAG_PRINC", "DIAG_SECUN"] + [f"DIAGSEC{i}" for i in range(1, 10)]

TESTE = "--teste" in sys.argv
if TESTE:
    UFS, ANO_INI, COMP_FIM_ANO, COMP_FIM_MES = ["PE"], 2016, 2016, 1

PASTA.mkdir(exist_ok=True)
pysus.set_cache(PASTA / "cache_pysus")


# ---- Funções ----------------------------------------------------------------
def baixar_mes(uf: str, ano: int, mes: int) -> pd.DataFrame | None:
    """Baixa um arquivo RD; tenta o espelho do PySUS e, se falhar, o FTP."""
    for fonte in ("catalog", "origin"):
        try:
            return pysus.ftp.sih(state=uf, year=ano, month=mes, group="RD",
                                 source=fonte, as_dataframe=True,
                                 show_progress=False)
        except Exception as e:  # noqa: BLE001
            print(f"   {uf} {ano}-{mes:02d} falhou via {fonte}: {e}")
    return None


def filtrar(df: pd.DataFrame) -> pd.DataFrame:
    df = df.astype(str)
    cols = [c for c in COLS_DIAG if c in df.columns]
    tem_cid = df[cols].apply(lambda s: s.str[:3].isin(CIDS)).any(axis=1)
    residente = df["MUNIC_RES"].str[:2] == UF_RES_IBGE
    return df[tem_cid & residente]


# ---- Download (um parquet por ano x UF; pode retomar se cair) ---------------
falhas = []
for ano in range(ANO_INI, COMP_FIM_ANO + 1):
    mes_fim = COMP_FIM_MES if ano == COMP_FIM_ANO else 12
    for uf in UFS:
        arq = PASTA / f"sih_{ano}_{uf}.parquet"
        if arq.exists():
            continue
        print(f">> {uf} {ano} (jan a {mes_fim:02d})")
        partes, ok = [], True
        for mes in range(1, mes_fim + 1):
            df = baixar_mes(uf, ano, mes)
            if df is None:
                ok = False
                falhas.append(f"{uf} {ano}-{mes:02d}")
                continue
            partes.append(filtrar(df))
            del df
        if ok:  # só grava o ano completo; se faltou mês, tenta de novo depois
            pd.concat(partes, ignore_index=True).to_parquet(arq, index=False)

if falhas:
    print("\nMeses que falharam (rode o script de novo para tentar outra vez):")
    print("  " + ", ".join(falhas))

# ---- Consolidação -----------------------------------------------------------
arquivos = sorted(PASTA.glob("sih_*_*.parquet"))
if not arquivos:
    sys.exit("Nenhum arquivo baixado.")
todos = pd.concat([pd.read_parquet(a) for a in arquivos], ignore_index=True)

todos["DT_INTER"] = pd.to_datetime(todos["DT_INTER"], format="%Y%m%d",
                                   errors="coerce")
todos["ANO_INTER"] = todos["DT_INTER"].dt.year

base = todos[todos["ANO_INTER"].between(ANO_INI, ANO_FIM)]
# IDENT 1 = AIH principal; 5 = continuação de longa permanência.
# Mantém só a principal para contar cada internação uma vez.
base = base[base["IDENT"] == "1"].drop_duplicates("N_AIH").copy()

# ---- Limpeza: sexo e idade incoerentes com gestação -------------------------
# SEXO: 1 = masculino; 2 e 3 = feminino (o código muda conforme a época).
# COD_IDADE 4 = idade em anos (2 = dias, 3 = meses -> AIHs de recém-nascido).
idade = pd.to_numeric(base["IDADE"], errors="coerce")
sexo_ok = base["SEXO"].isin(["2", "3"])
idade_ok = (base["COD_IDADE"] == "4") & idade.between(IDADE_MIN, IDADE_MAX)
print(f"\nRemovidas por sexo incoerente: {(~sexo_ok).sum()}")
print(f"Removidas por idade fora de {IDADE_MIN}-{IDADE_MAX} anos: "
      f"{(sexo_ok & ~idade_ok).sum()}")
base = base[sexo_ok & idade_ok].copy()

# ---- Exclusão: transferências -----------------------------------------------
# Quem foi transferida pode ter ido à UTI em outro hospital, o que não aparece
# nesta AIH; excluídas para não distorcer o desfecho.
transf = base["COBRANCA"].isin(COBRANCA_TRANSF)
print(f"Removidas por transferência (COBRANCA {'/'.join(COBRANCA_TRANSF)}): "
      f"{transf.sum()}\n")
base = base[~transf].copy()

# ---- Variáveis de análise ---------------------------------------------------
cols = [c for c in COLS_DIAG if c in base.columns]
cid3 = base[cols].apply(lambda s: s.str[:3])
for cod in CIDS:
    base[f"tem_{cod}"] = (cid3 == cod).any(axis=1)

base["grupo_mais_grave"] = "O13 Hipertensão gestacional"
base.loc[base["tem_O11"], "grupo_mais_grave"] = "O11 Pré-eclâmpsia sobreposta"
base.loc[base["tem_O14"], "grupo_mais_grave"] = "O14 Pré-eclâmpsia"
base.loc[base["tem_O15"], "grupo_mais_grave"] = "O15 Eclâmpsia"

# Caso de pré-eclâmpsia (inclui sobreposta e eclâmpsia); O13 isolado fica False
base["caso_pe"] = base["tem_O11"] | base["tem_O14"] | base["tem_O15"]

base["posicao_cid"] = base["DIAG_PRINC"].str[:3].isin(CIDS).map(
    {True: "Diagnóstico principal", False: "Apenas diagnóstico secundário"})

# ---- Saídas -----------------------------------------------------------------
sufixo = "_TESTE" if TESTE else ""
base.to_csv(PASTA / f"sih_PE_O11_O15_{ANO_INI}_{ANO_FIM}{sufixo}.csv",
            index=False)

resumo = (base.groupby(["ANO_INTER", "grupo_mais_grave", "posicao_cid"])
              .size().rename("internacoes").reset_index())
resumo.to_csv(PASTA / f"resumo_por_ano{sufixo}.csv", index=False)

pd.set_option("display.width", 120)
print(resumo.to_string(index=False))
print(f"\nTotal de internações: {len(base):,}")
