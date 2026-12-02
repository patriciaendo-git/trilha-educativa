"""
Base de modelagem — desfecho grave (UTI ou óbito) entre internações por pré-eclâmpsia (PE, 2016–2025)

Lê a base gerada por sih_sindromes_hipertensivas_PE.py e mantém só:
  - casos de pré-eclâmpsia (caso_pe: O11, O14 ou O15);
  - preditores conhecidos na admissão;
  - o desfecho principal `desfecho_grave` (UTI ou óbito), mais `uti` e `obito`
    separados para sensibilidade.
Ver METODOLOGIA.md, seções 6 e 7.

Uso:
    python preparar_base_modelo.py              # base de modelagem (parquet)
    python preparar_base_modelo.py --publicar   # também gera o CSV publicado na trilha

Colunas de identificação, que não entram como preditores: N_AIH, dt_inter,
cnes (hospital) e munic_mov (município do hospital).

Saídas:
  saida_sih/base_modelo_uti.parquet        todos os hospitais
  saida_sih/base_modelo_uti_cisam.parquet  só o CISAM (CNES 2711613)
"""

import sys
from pathlib import Path

import pandas as pd

PASTA = Path("saida_sih")
ENTRADA = PASTA / "sih_PE_O11_O15_2016_2025.csv"
SAIDA = PASTA / "base_modelo_uti.parquet"

# Recorte por hospital: CISAM (Centro Integrado de Saúde Amaury de Medeiros, Recife)
CNES_CISAM = "2711613"
SAIDA_CISAM = PASTA / "base_modelo_uti_cisam.parquet"

# Versão pública (trilha do dotLAB): sem as colunas de identificação
SAIDA_PUBLICA = PASTA / "sophia-pre-eclampsia-sih-pe-2016-2025.csv"
COLS_IDENTIFICACAO = ["N_AIH", "dt_inter", "cnes", "munic_mov"]

COLS_DIAG = ["DIAG_PRINC", "DIAG_SECUN"] + [f"DIAGSEC{i}" for i in range(1, 10)]

RACA_COR = {"01": "Branca", "02": "Preta", "03": "Parda", "04": "Amarela",
            "05": "Indígena", "99": "Ignorado"}
CAR_INT = {"01": "Eletiva", "02": "Urgência"}
COBRANCA_OBITO = ("41", "42", "43", "65", "66", "67")
SUBTIPO_O14 = {"O140": "O14.0 leve/moderada", "O141": "O14.1 grave",
               "O142": "O14.2 HELLP", "O149": "O14.9 não especificada"}

# Comorbidades anotadas na AIH. Podem ter sido registradas durante a internação
# (possível vazamento) — por isso o prefixo dx_, para testar com e sem.
COMORBIDADES = {
    "dx_diabetes": ("O24",),
    "dx_obesidade": ("E66",),
    "dx_gemelar": ("O30",),
    "dx_hipertensao_cronica": ("O10", "I10", "I11", "I12", "I13", "I15"),
}

df = pd.read_csv(ENTRADA, dtype=str, keep_default_na=False)
df = df[df["caso_pe"] == "True"].copy()

cols = [c for c in COLS_DIAG if c in df.columns]
cid = df[cols].apply(lambda s: s.str.strip())
cid3 = cid.apply(lambda s: s.str[:3])

# Subtipo de O14: primeiro O14 encontrado, priorizando o diagnóstico principal
def subtipo(linha: pd.Series) -> str:
    for c in linha:
        if c[:3] == "O14":
            return SUBTIPO_O14.get(c[:4], "O14 sem subtipo")
    return "Sem O14"

dt = pd.to_datetime(df["DT_INTER"], errors="coerce")
idade = pd.to_numeric(df["IDADE"], errors="coerce").astype("Int64")

base = pd.DataFrame({
    # identificação (não usar como preditor)
    "N_AIH": df["N_AIH"],
    "dt_inter": dt,
    # hospital de internação (não usar como preditor; serve para filtrar e
    # para estudar o hospital como confundidor). CISAM = 2711613.
    "cnes": df["CNES"].str.strip().str.zfill(7),
    "munic_mov": df["MUNIC_MOV"],
    # preditores da admissão
    "ano": dt.dt.year.astype("Int64"),
    "mes": dt.dt.month.astype("Int64"),
    "idade": idade,
    "faixa_etaria": pd.cut(idade, [9, 19, 34, 55],
                           labels=["10-19", "20-34", "35-55"]),
    "raca_cor": df["RACA_COR"].map(RACA_COR).fillna("Ignorado"),
    "munic_res": df["MUNIC_RES"],
    "carater": df["CAR_INT"].map(CAR_INT).fillna("Outro"),
    "grupo": df["grupo_mais_grave"].str[:3],
    "subtipo_o14": cid.apply(subtipo, axis=1),
    "cid_principal": df["posicao_cid"].eq("Diagnóstico principal"),
})
for nome, cods in COMORBIDADES.items():
    base[nome] = cid3.isin(cods).any(axis=1)

# desfechos
# uti: passou pela UTI nesta AIH
# obito: MORTE = 1 ou COBRANCA de óbito (41-43 óbito; 65-67 óbito da gestante)
# desfecho_grave (ALVO PRINCIPAL): UTI ou óbito — evita rotular como "bom"
#   quem morreu sem chegar à UTI
base["uti"] = (pd.to_numeric(df["UTI_MES_TO"], errors="coerce")
               .fillna(0).gt(0).astype("int8"))
base["obito"] = (df["MORTE"].eq("1")
                 | df["COBRANCA"].isin(COBRANCA_OBITO)).astype("int8")
base["desfecho_grave"] = (base["uti"] | base["obito"]).astype("int8")

for c in ["faixa_etaria", "raca_cor", "carater", "grupo", "subtipo_o14"]:
    base[c] = base[c].astype("category")

base = base.reset_index(drop=True)
base.to_parquet(SAIDA, index=False)

cisam = base[base["cnes"] == CNES_CISAM].reset_index(drop=True)
cisam.to_parquet(SAIDA_CISAM, index=False)

# ---- Versão pública (opcional) ----------------------------------------------
# Tira o número da AIH, a data exata da internação, o hospital e o município
# do hospital. Ficam ano e mês. É o CSV publicado na trilha do dotLAB.
if "--publicar" in sys.argv:
    publica = base.drop(columns=COLS_IDENTIFICACAO)
    publica.to_csv(SAIDA_PUBLICA, index=False)
    print(f"Versão pública: {len(publica):,} linhas x {publica.shape[1]} colunas "
          f"-> {SAIDA_PUBLICA}")

print(f"Base de modelagem: {len(base):,} linhas x {base.shape[1]} colunas -> {SAIDA}")
print(f"Base CISAM (CNES {CNES_CISAM}): {len(cisam):,} linhas -> {SAIDA_CISAM} | "
      f"uti={cisam['uti'].sum()} obito={cisam['obito'].sum()} "
      f"desfecho_grave={cisam['desfecho_grave'].sum()}")
for d in ["uti", "obito", "desfecho_grave"]:
    print(f"{d}: {base[d].sum():,} ({base[d].mean():.2%})")
print(pd.crosstab(base["uti"], base["obito"]), "\n")
for c in ["grupo", "subtipo_o14", "faixa_etaria", "raca_cor", "carater"]:
    t = base.groupby(c, observed=True)["desfecho_grave"].agg(["size", "mean"])
    t["mean"] = (t["mean"] * 100).round(1)
    print(t.rename(columns={"size": "n", "mean": "% grave"}).to_string(), "\n")
dx = [c for c in base if c.startswith("dx_")]
print(base[dx + ["cid_principal"]].mean().mul(100).round(1)
      .rename("% com o marcador").to_string())
