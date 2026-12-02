# Pré-eclâmpsia em Pernambuco (SIH/SUS): definições e decisões

Documento de método do script [`sih_sindromes_hipertensivas_PE.py`](sih_sindromes_hipertensivas_PE.py).
Registra o que foi definido, por quê, e o que ficou de fora. Última revisão: 02/12/2026.

---

## 1. Pergunta de pesquisa

**Entre mulheres residentes em Pernambuco internadas no SUS com pré-eclâmpsia, prever quais
vão precisar de UTI, usando apenas informações disponíveis na admissão.**

### Por que não "predizer pré-eclâmpsia"
Essa opção foi avaliada e descartada, porque o SIH não serve para isso:

- **Não há grupo de comparação adequado.** A base só tem gestantes que já foram internadas.
- **Há vazamento de informação.** A AIH é preenchida durante a internação, quando o diagnóstico
  já foi feito. Diagnósticos, procedimentos, UTI e desfecho são consequências da pré-eclâmpsia,
  e não sinais que vêm antes dela.
- **Faltam os preditores clínicos estabelecidos:** pré-eclâmpsia em gestação anterior,
  nuliparidade, IMC, pressão arterial média no 1º trimestre, Doppler das artérias uterinas,
  PlGF/PAPP-A. O SIH também não permite ligar gestações da mesma mulher.

Para predizer a pré-eclâmpsia em si, seria preciso dados de pré-natal, como e-SUS APS ou
prontuário, ou bases ligadas com identificação (por exemplo SINASC + SIH, com aprovação ética).

---

## 2. Fonte de dados

| Item | Definição |
|---|---|
| Sistema | SIH/SUS, arquivos **RD** (AIH reduzida) |
| Acesso | PySUS 2.12.3 (`pysus.ftp.sih`), pelo espelho do PySUS, com o FTP do DATASUS como alternativa |
| UF dos arquivos | **Somente PE** |
| Competências | jan/2016 a **jun/2026** (126 arquivos) |
| Período de análise | Internações com `DT_INTER` entre **01/01/2016 e 31/12/2025** |

**Por que baixar até jun/2026:** as AIHs são processadas no mês em que o hospital as apresenta,
o que pode ser meses depois da internação. Na primeira rodada, as competências de 2026
acrescentaram 228 internações de 2025.

**Por que só PE:** o SIH organiza os arquivos pelo estado do **hospital**. Residentes de PE
internadas em outro estado não entram na análise. Foi uma decisão consciente para simplificar,
porque os estados vizinhos foram avaliados e retirados. O script tem as listas do Nordeste e
do Brasil prontas, comentadas.

---

## 3. Universo (critérios de inclusão)

Uma linha = uma internação (AIH), que entra se cumprir **todos** os critérios:

1. **Residente em PE:** `MUNIC_RES` começa com `26`.
2. **Tem um dos CIDs de interesse em qualquer posição:** `DIAG_PRINC`, `DIAG_SECUN` ou `DIAGSEC1`–`DIAGSEC9`
   (comparando os 3 primeiros caracteres).
3. **É AIH principal:** `IDENT == "1"`. As AIHs de continuação de longa permanência (`IDENT == "5"`)
   são descartadas.
4. **Não está duplicada:** `N_AIH` único.
5. **Internação no período:** ano de `DT_INTER` entre 2016 e 2025.

---

## 4. Definição de caso

### CIDs baixados
| CID | Descrição | Papel |
|---|---|---|
| **O11** | Hipertensão pré-existente com pré-eclâmpsia sobreposta | **Caso** |
| O13 | Hipertensão gestacional sem proteinúria | Baixado, **não é caso** |
| **O14** | Pré-eclâmpsia | **Caso** |
| **O15** | Eclâmpsia | **Caso** |

**`caso_pe = tem_O11 OU tem_O14 OU tem_O15`.** As internações com O13 isolado ficam na base,
mas com `caso_pe = False`.

### Hierarquia (`grupo_mais_grave`)
Quando há mais de um CID, vale o mais grave: **O15 > O14 > O11 > O13**.

### Por que incluir O11
É pré-eclâmpsia pelos critérios clínicos (ISSHP, ACOG). Deixar O11 de fora subestimaria os
casos em 2.007 internações no período. A literatura descreve a forma sobreposta como mais grave,
mas nesta base o O11 teve **menos** UTI (7,2%) que o O14 (11,9%). Pode ser um efeito da
codificação, por exemplo casos graves registrados como O14.1 + O10. Mas o uso desse código
varia muito entre os anos (18 em 2016, 545 em 2022), o que indica diferenças na forma de codificar.

### CIDs avaliados e não incluídos
Levantamento feito em todas as 1.093.908 AIHs obstétricas (capítulo O) de residentes de PE,
2016–2025, com os mesmos critérios de limpeza.

| CID | Total | Fora da base O13–O15 | Decisão |
|---|---:|---:|---|
| O10 hipertensão pré-existente | 22.423 | 22.034 | Não é caso (hipertensão crônica sem pré-eclâmpsia) |
| O12 edema/proteinúria **sem** hipertensão | 79 | 69 | Não é pré-eclâmpsia |
| O16 hipertensão materna não especificada | 12.041 | 11.933 | Ambíguo. **Candidato a análise de sensibilidade** (não baixado) |
| I10–I15 hipertensão (capítulo I) | 328 | 253 | Não define caso |
| O14.2 síndrome HELLP | 0 | — | Não aparece. A HELLP deve estar codificada em O14.1 |
| R80 proteinúria isolada | 0 | — | Não aparece |
| O45, O36.5, N17/O90.4, O26.6, D69.5/6 | — | — | Complicações, não definição de caso. Podem virar indicadoras |

**Atenção ao O16:** o uso caiu de 2.018 (2016) para cerca de 600 por ano (2021–2025). Parte do
aumento de O14 ao longo do tempo pode ser só migração de código, e não aumento real.

### O que **não** usar para definir caso
Os procedimentos `PROC_REA` **0303100036** e **0303100044** **não** são específicos de
distúrbio hipertensivo. Eles aparecem com diabetes (O24), cardiomiopatia (I42), infecção
urinária (O23), hemorragia (O20) etc. Dos 80.323 registros com esses códigos, 48.157 não têm
nenhum CID de O10 a O16. `CID_MORTE` também não traz nenhum código hipertensivo.

---

## 5. Limpeza e exclusões

Aplicadas nesta ordem, depois dos critérios de inclusão:

| Etapa | Regra | Removidas | Motivo |
|---|---|---:|---|
| Sexo | Manter `SEXO` em `2` ou `3` (feminino) | 11 | Registros com sexo masculino são erro de registro |
| Idade | Manter `COD_IDADE == "4"` (anos) **e** `IDADE` entre **10 e 55** | 16 | Idade em dias ou meses indica AIH de recém-nascido. Extremos implausíveis |
| Transferência | Excluir `COBRANCA` **31 ou 32** | 2.207 | A UTI pode ter acontecido no hospital de destino, e isso não aparece na AIH de origem |

Os números se referem à base O11 + O13–O15 completa (inclui O13 isolado).

Os parâmetros ficam no topo do script: `IDADE_MIN`, `IDADE_MAX`, `COBRANCA_TRANSF`.

**Efeito colateral:** na base O13–O15, a limpeza de sexo e idade removeu 2 dos 64 óbitos.

---

## 6. Desfecho: UTI ou óbito (`desfecho_grave`)

**Desfecho principal: `desfecho_grave = uti OU obito`**, uma aproximação de morbidade materna grave.

- `uti = UTI_MES_TO > 0`
- `obito = MORTE == "1"` ou `COBRANCA` em 41–43 / 65–67. Os dois critérios coincidem em 100% dos casos.

| | Sem óbito | Com óbito |
|---|---:|---:|
| **Sem UTI** | 55.419 | **17** |
| **Com UTI** | 7.819 | 36 |

**Por que juntar:** só a UTI deixaria **17 mulheres que morreram sem passar pela UTI** marcadas
como desfecho bom. A permanência delas teve mediana de 2 dias e máximo de 7, o que sugere óbito
antes de conseguir leito ou numa unidade sem UTI. O composto acrescenta só 17 casos
(**7.872, 12,44%**), mas corrige esse erro de classificação. `uti` e `obito` continuam
disponíveis separados, para análise de sensibilidade.

### Componente UTI
**`uti = UTI_MES_TO > 0`.** Na base final (63.291 casos com `caso_pe`, já sem transferências):

- 7.855 casos com UTI (**12,4%**), entre 9,9% e 15,2% em todos os anos;
- por grupo: **O11 7,2%**, **O14 11,9%**, **O15 35,9%**;
- `UTI_MES_TO`, `MARCA_UTI` e `VAL_UTI` concordam em 100% dos registros;
- tipos de UTI: `75` UTI adulto II (6.037), `76` UTI adulto III (1.735), `51` (14);
- não há registro de UCI.

**Por que o óbito não é desfecho isolado:** são só 53 óbitos entre os casos em 10 anos, poucos
demais para um modelo. Ele entra como componente do `desfecho_grave`.

### Base final (rodada de 02/12/2026)
| Grupo mais grave | Casos |
|---|---:|
| O14 Pré-eclâmpsia | 59.571 |
| O11 Pré-eclâmpsia sobreposta (sem O14/O15) | 2.007 |
| O15 Eclâmpsia | 1.713 |
| **Total `caso_pe`** | **63.291** |

Casos por ano: de 4.648 (2016) a 7.266 (2023).
O CSV tem 97.845 internações no total, incluindo O13 isolado (`caso_pe = False`).

---

## 7. Preditores

**Regra: só entra o que se sabe na admissão.**

| Usar | Não usar (vazamento) |
|---|---|
| `IDADE` (e faixa etária) | `PROC_REA` (o tratamento decorre do quadro) |
| `RACA_COR` (25% é "99", ignorado) | `DIAS_PERM`, `QT_DIARIAS`, `DT_SAIDA` |
| `MUNIC_RES` (região de saúde) | `VAL_*` (custos, inclusive de UTI) |
| `CAR_INT` (eletiva/urgência) | `COBRANCA`, `MORTE` (desfecho) |
| Subtipo do CID O14 (4º caractere) | Variáveis de UTI (são o alvo) |
| `grupo_mais_grave`, `posicao_cid` | |
| `ANO_INTER`, mês (sazonalidade) | |

**Ponto em aberto:** os diagnósticos secundários (O24 diabetes, E66 obesidade, O30 gemelar)
seriam bons preditores. Mas não dá para saber se foram anotados na admissão ou durante a
internação, então podem carregar algum vazamento. Sugestão: testar o modelo com e sem eles.

**Ressalva:** `grupo` e `subtipo_o14` também vêm dos diagnósticos da AIH, que é fechada na alta.
Uma eclâmpsia (O15) que começou durante a internação já entraria como preditor. Esse vazamento
é menor que o dos diagnósticos secundários, mas existe. Vale citar como limitação.

### Base de modelagem (`preparar_base_modelo.py`)
Gera `saida_sih/base_modelo_uti.parquet`: **63.291 linhas × 21 colunas**, sem nenhum valor ausente.
O nome do arquivo ficou da versão anterior. O alvo agora é `desfecho_grave`.

| Coluna | Tipo | Conteúdo |
|---|---|---|
| `N_AIH`, `dt_inter` | identificação | **Não usar como preditor** |
| `cnes`, `munic_mov` | texto | Hospital (CNES, 7 dígitos) e município do hospital. **Não usar como preditor** |
| `ano`, `mes` | inteiro | Ano e mês da internação |
| `idade` | inteiro | Idade em anos (10–55) |
| `faixa_etaria` | categoria | 10–19 / 20–34 / 35–55 |
| `raca_cor` | categoria | Branca, Preta, Parda, Amarela, Indígena, Ignorado |
| `munic_res` | texto | Código IBGE de 6 dígitos (185 municípios) |
| `carater` | categoria | Urgência / Eletiva |
| `grupo` | categoria | O11 / O14 / O15 (o mais grave) |
| `subtipo_o14` | categoria | O14.0, O14.1, O14.9, sem subtipo, ou "Sem O14" (casos de O11 e de O15 sem O14) |
| `cid_principal` | booleano | O CID de pré-eclâmpsia é o diagnóstico principal |
| `dx_diabetes` (O24), `dx_obesidade` (E66), `dx_gemelar` (O30), `dx_hipertensao_cronica` (O10, I10–I15) | booleano | Comorbidades. **Possível vazamento**: testar com e sem |
| `desfecho_grave` | 0/1 | **Desfecho principal** (UTI ou óbito) |
| `uti`, `obito` | 0/1 | Componentes, para sensibilidade. **Não usar como preditores** |

**Primeiras observações (taxa de UTI):**
- **Grupo:** O15 35,9%, O14 11,9%, O11 7,2%.
- **Subtipo:** O14.9 "não especificada" (13,5%) tem mais UTI que O14.1 "grave" (12,6%), e
  O14.0 tem 5,3%. Isso indica que o subtipo é registrado de forma pouco consistente.
- **Raça/cor:** Parda 14,5%, Preta 9,5%, Branca 7,9%. Pode haver confundimento por território
  e acesso a leito de UTI. Analisar junto com `munic_res`.
- **Comorbidades raras:** diabetes 4,2%, obesidade 0,7%, gemelar 0,4%, hipertensão crônica 0,5%.
  As três últimas devem ajudar pouco.
- **Caráter:** 99% são urgência, então essa variável quase não varia.

**Próximo passo sugerido:** agrupar `munic_res` em regiões de saúde (GERES) ou macrorregiões.
Isso precisa de uma tabela de correspondência da SES-PE, que ainda não foi obtida.

---

## 7b. Modelo de referência (`treinar_modelo_base.py`)

**Validação temporal:** treino com 2016–2022 (42.686 casos, 12,7% graves) e teste com
2023–2025 (20.605 casos, 11,8% graves). Preditores: `idade`, `mes`, `raca_cor`, `carater`,
`grupo`, `subtipo_o14`, `munic_res`, `cid_principal`, com e sem as `dx_*`.

| Modelo | AUC-ROC | AUC-PR | Brier |
|---|---:|---:|---:|
| Regra: taxa por grupo | 0,528 | 0,137 | 0,103 |
| Logística (sem dx) | **0,649** | 0,262 | 0,099 |
| Boosting (sem dx) | 0,635 | 0,278 | 0,098 |
| Logística (com dx) | 0,651 | 0,266 | 0,099 |
| Boosting (com dx) | 0,637 | **0,282** | 0,098 |

A referência de AUC-PR (o que se obteria ao acaso) é a prevalência no teste, 0,118.

**Leitura:**
- **O desempenho é modesto,** como já se esperava pela falta de preditores clínicos. O modelo
  separa melhor que o acaso (a AUC-PR é mais que o dobro da prevalência), mas está longe de
  servir para uso clínico.
- **As comorbidades `dx_*` quase não acrescentam nada** (+0,002 a +0,004). Podem sair do modelo,
  e com isso some o risco de vazamento que elas traziam.
- **Concentração de risco:** os 10% de maior risco concentram 32% dos desfechos graves, com
  taxa de 38% nesse grupo.
- **Calibração ruim nos decis baixos:** o modelo prevê de 0,3% a 4% e o observado é de 5% a 13%.
  Precisaria ser recalibrado antes de usar as probabilidades.

**O que o modelo está aprendendo:**
- **`munic_res` responde pela maior parte do poder preditivo** (queda de 0,115 na AUC quando
  embaralhado). A taxa de desfecho grave vai de 3% a 57% entre municípios, e é estável no tempo
  (correlação 0,875 entre treino e teste). O caso extremo é 261110 (Petrolina), com 48,7%
  em 4.604 casos.
  **Interpretação:** isso deve refletir onde a mulher é atendida e se esse hospital interna em
  UTI por rotina (oferta de leitos, protocolo local), e não a gravidade clínica dela. O
  município funciona como um substituto do hospital, que o projeto declarou irrelevante. Mas
  aqui o hospital é um **confundidor** do desfecho.
- **`cid_principal` inverteu de sentido entre os períodos.** Quando o CID de pré-eclâmpsia era
  só secundário, a taxa de desfecho grave foi 4,4% no treino e 14,2% no teste. Quando era
  principal, foi 14,4% e 11,0%. Isso indica mudança na forma de codificar a partir de 2023. O
  modelo aprende a relação antiga e erra no teste (a importância por permutação dá −0,043).
- O `subtipo_o14` vem em segundo lugar (0,035). Idade, raça/cor, caráter e mês contribuem pouco.

**Próximos passos sugeridos:**
1. Decidir como tratar `munic_res`: tirar, agrupar por GERES, ou assumir no texto que o modelo
   mede "risco de desfecho grave dado o local de atendimento".
2. Tirar `cid_principal`, ou modelar a mudança de codificação.
3. Recalibrar (por exemplo, com regressão isotônica ou Platt usando os dados mais recentes).

---

## 7c. Recorte do CISAM (CNES 2711613)

`preparar_base_modelo.py` também grava `saida_sih/base_modelo_uti_cisam.parquet`, só com as
internações do **Centro Integrado de Saúde Amaury de Medeiros (CISAM), Recife**: **5.910 casos ×
21 colunas** (as mesmas colunas da base completa).

| Item | CISAM |
|---|---|
| Grupo | O14 5.769 · O15 110 · O11 31 |
| Subtipo O14 | O14.1 3.855 · O14.0 1.280 · O14.9 663 |
| Casos por ano | 300 a 319 (2016–2018), 705 a 1.006 (2019–2022), 436 a 620 (2023–2025) |
| Município de residência | Recife 1.494, Olinda 1.125, Paulista 528, Jaboatão 276 (top 4) |
| `uti` | **0** (`MARCA_UTI = 00` e `VAL_UTI = 0` em todas as AIHs) |
| `obito` | **1** |
| `desfecho_grave` | **1 caso (0,02%)** |
| Transferências excluídas antes (`COBRANCA` 31) | 57 |

**Consequência:** no CISAM, `desfecho_grave` quase não ocorre. O hospital não registra diárias de
UTI nas AIHs de pré-eclâmpsia, e os casos que precisam de UTI provavelmente **são transferidos**.
Essas transferências foram excluídas na seção 5. **Não é possível treinar o modelo de UTI ou
óbito só com o CISAM.** Para estudar o CISAM, seria preciso outro desfecho, por exemplo a própria
transferência (o que exige reincluir `COBRANCA` 31/32 para esse recorte), o tempo de permanência,
ou o desfecho fetal/neonatal (`COBRANCA` 63–65).

---

## 8. Atributos descartados

Decisão do projeto: **o hospital não é variável de interesse como preditor.** Desde 02/12/2026, `CNES` e `MUNIC_MOV` voltam à base de modelagem como colunas de identificação (`cnes`, `munic_mov`), para filtrar hospitais (por exemplo, o CISAM, CNES 2711613) e para estudar o hospital como confundidor. Não entram nos modelos.

- **Hospital e gestão:** `CGC_HOSP`, `CNPJ_MANT`, `NATUREZA`, `NAT_JUR`, `GESTAO`, `GESTOR_*`
- **Faturamento:** `VAL_*` (exceto `VAL_TOT`, se houver análise de custo), `US_TOT`, `RUBRICA`, `FINANC`, `FAEC_TP`, `REGCT`, `COMPLEX`
- **Processamento e auditoria:** `ANO_CMPT`, `MES_CMPT`, `SEQUENCIA`, `REMESSA`, `SEQ_AIH5`, `NUM_PROC`, `CPF_AUT`, `AUD_JUST`, `SIS_JUST`, `UF_ZI`
- **Quase vazios:** `INSTRU`, `NUM_FILHOS`, `CONTRACEP*` (2,4% preenchidos), `VINCPREV` (0%), `DIAGSEC4`–`DIAGSEC9`, `TPDISEC*`
- **Dados pessoais desnecessários:** `CEP`, `NASC`, `CBOR`, `CNAER`, `HOMONIMO`, `NACIONAL`, `ETNIA`

> Situação: o CSV de `sih_sindromes_hipertensivas_PE.py` continua com todas as colunas do RD.
> A seleção é aplicada em `preparar_base_modelo.py`, que gera a base de modelagem (seção 7).

---

## 9. Limitações conhecidas

1. **Só hospitais de PE:** residentes atendidas em outros estados ficam de fora.
2. **Possível duplicidade de episódios:** cerca de 11% das AIHs de O14 terminam com `COBRANCA`
   22 ou 26 (permanência). A mesma internação pode ter gerado mais de uma AIH com `IDENT = 1`.
   Isso ainda não foi tratado.
3. **Mudanças na forma de codificar ao longo do tempo:** O16 caiu e O11 oscila. Isso afeta a
   interpretação de tendências.
4. **Pico de eclâmpsia (O15) em 2016:** 391 casos contra 112 a 222 nos outros anos. 219 deles
   vêm de um único hospital, então parece problema de registro. Como hospital não é variável do
   projeto, o pico foi mantido. Vale citá-lo se O15 for analisado por ano.
5. **Raça/cor ignorada** em cerca de 25% dos casos.
6. **Tudo é salvo como texto** (`astype(str)`). Converter tipos na leitura; vazios aparecem como `"nan"`.
7. **`pysus.set_cache` não tem efeito:** os arquivos brutos ficam em `~/pysus/downloads/` (cerca de 390 MB).

---

## 10. Como reproduzir

```bash
uv venv .venv --python 3.12
uv pip install --python .venv "pysus>=2" pandas pyarrow
.venv/bin/python sih_sindromes_hipertensivas_PE.py --teste   # só PE, jan/2016
.venv/bin/python sih_sindromes_hipertensivas_PE.py           # completo
.venv/bin/python preparar_base_modelo.py                     # base de modelagem
.venv/bin/python preparar_base_modelo.py --publicar          # + CSV público da trilha (sem N_AIH, dt_inter, cnes, munic_mov)
uv pip install --python .venv scikit-learn
.venv/bin/python treinar_modelo_base.py                      # modelo de referência
```

- O modo `--teste` grava `saida_sih/sih_2016_PE.parquet` só com janeiro. **Apague esse arquivo
  antes da rodada completa.**
- Ao mudar `CIDS`, apague todos os `saida_sih/sih_*_*.parquet`, porque o filtro de CID roda no download.

**Saídas** (`saida_sih/`):
- `sih_AAAA_PE.parquet`: intermediários por ano de competência
- `sih_PE_O11_O15_2016_2025.csv`: base de análise
- `resumo_por_ano.csv`: contagem por ano × grupo × posição do CID
- `base_modelo_uti.parquet`: base de modelagem, só com os casos de pré-eclâmpsia e os preditores da admissão
- `base_modelo_uti_cisam.parquet`: o mesmo, só com o CISAM (CNES 2711613)
- `sophia-pre-eclampsia-sih-pe-2016-2025.csv` (com `--publicar`): versão pública da base de modelagem, publicada na trilha do dotLAB

---

## 11. Histórico de decisões

| Data | Decisão |
|---|---|
| 02/12/2026 | Universo inicial: O13–O15, residentes de PE, 2016–2025, CID em qualquer posição |
| 02/12/2026 | UFs: começou com PE + 5 vizinhos, passou pelo Nordeste inteiro e ficou **só PE** |
| 02/12/2026 | Limpeza: removidos registros com sexo masculino e idade fora de 10–55 anos ou sem idade em anos |
| 02/12/2026 | Hospital declarado irrelevante para o projeto |
| 02/12/2026 | Pergunta definida: predizer UTI entre internadas com pré-eclâmpsia (e não predizer a pré-eclâmpsia em si) |
| 02/12/2026 | **O11 incluído** na definição de caso. O16 fica só como possível sensibilidade |
| 02/12/2026 | **Transferências (`COBRANCA` 31/32) excluídas** |
| 02/12/2026 | Base de modelagem criada: 63.291 casos, preditores da admissão e desfecho `uti` |
| 02/12/2026 | **Desfecho principal passa a ser `desfecho_grave` (UTI ou óbito)**: 7.872 casos (12,44%) |
| 02/12/2026 | Modelo de referência: AUC-ROC 0,65 (logística, teste 2023–2025). O município domina, e `cid_principal` mudou de comportamento ao longo do tempo |
| 02/12/2026 | `cnes` e `munic_mov` voltam à base de modelagem (identificação, não preditores). CISAM (CNES 2711613): 5.910 casos de pré-eclâmpsia, nenhum com UTI e 1 óbito na AIH |
