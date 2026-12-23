# -*- coding: utf-8 -*-
r"""Layout `feira_de_santana_nfse_nacional`, scan íntegro INCLINADO: NFS-e
INFRATECH SERVICOS DE ENGENHARIA LTDA (09.029.230/0001-58) -> SINAL
CONSTRUTORA LTDA (33.811.381/0001-48), nº 2026000001150 (R$ 1.555,00) e
nº 2026000001151 (R$ 1.490,00), emitidas 14/12/2026, obra em Lajedinho/BA
(ISS exigível em Lajedinho, retido pelo tomador).

Folha alimentada torta (+1,20 e +1,55 graus) e um risco vertical de sujeira do
vidro do scanner atravessando a página. Antes (main 1872ef6): Valor dos
Serviços 0,00 / 1.415,50 (a B.C. do IBS/CBS), IR, PIS/COFINS/CSLL Retido e ISS
retido zerados (sentinela), DataEmissao 2027-01-14 (o "Vencimento" da
descrição) na 1150, item 03115 e tomador com CNPJ sentinela e logradouro
"LA) eretas PIQUEIRA DIAS" na 1151, municípios dos endereços e de incidência
em Feira de Santana.

`TEXTO_1150`/`TEXTO_1151` são a saída REAL do pipeline (`_extract_via_ocr`)
sobre os PDFs: linhas sintéticas FEIRANAC_* dos recortes (no modo corrigido:
página desentortada pela inclinação medida e risco vertical branqueado) +
leitura de página inteira. O carimbo manuscrito CC/CF/RATEIO/026/VISTO não
entra em campo nenhum.
"""

import os

import pytest

from src.extractors import feira_nfse_nacional as fn
from src.extractors import pdf_extractor as pdf_extractor_mod
from src.extractors.pdf_extractor import LAYOUT_FEIRA_NFSE_NACIONAL, SPPdfExtractor
from src.transformers.abrasf_transformer import Abrasf201Transformer
from src.transformers.conjunto_dados_transformer import ConjuntoDadosTransformer

FIXTURES = os.path.join(os.path.dirname(__file__), "fixtures")

TEXTO_1150 = r'''FEIRANAC_CORRECAO: inclinacao=+1.20 riscos=1
FEIRANAC_CHAVE: 29108001209029230000158202600000115026120417240704
FEIRANAC_END_PREST: RUA CORREDOR DOS ARACAS, 991, Sim|44086690|Feira de Santana|BA
FEIRANAC_CNPJ_PREST_SUFIXO: 09029230000158
FEIRANAC_END_TOM: R Z EVANGELINA SIQUEIRA DIAS, 9995 - NOVA POJUCA|48120000|Pojuca|BA
FEIRANAC_CNPJ_TOM_SUFIXO: 33811381000148
FEIRANAC_CNAE: 7120100
FEIRANAC_VALOR_LIQUIDO: 1.381,62
FEIRANAC_SERVICO: SERVIÇO PRESTADO
FEIRANAC_SERVICO: 0719 - Acompanhamento e fiscalização da execução de obras de engenharia, arquitetura e urbanismo. CNAE: 7120100.
FEIRANAC_SERVICO: NBS: 114021500 - CST: 200 - Classificação Tributária: 200052 - Indicador de Operação: 030102.
FEIRANAC_SERVICO: rara aaa errar cerne ras te (cena errar nara marra pe eee era e im ma er meme o
FEIRANAC_DESC: Prestação de Serviço: Ensaio de resistência a compressão de concreto.
FEIRANAC_DESC: Taxa Administrativa e Emissão de Laudos.
FEIRANAC_DESC: Período: Outubro/2026
FEIRANAC_DESC: Forma de pagamento: Boleto
FEIRANAC_DESC: Vencimento: 14/01/2027. RÁTEIO
FEIRANAC_DESC_CORTADO: 0
FEIRANAC_DESCSCAN: Prestação de Serviço: Ensaio de resistência a compressão de concreto.
FEIRANAC_DESCSCAN_DIVERGENTE: Prestação de Serviço: Ensaio de resistência a compressão de concreto.|Prestação de Serviço: Ensaio de resistência a compressão de c / Prestação de Serviço: Ensaio de resistência a compressão de c: / Prestação de Serviço: Ensaio de resistência a compressão de concreto, / Prestação de Serviço: Ensaio de resistência a compressão de ct / Prestação de Serviço: Ensaio de resistência a compressão de cí
FEIRANAC_DESCSCAN: Taxa Administrativa e Emissão de Laudos.
FEIRANAC_DESCSCAN: Obra : 026 CONDER
FEIRANAC_DESCSCAN: Período: Outubro/2026
FEIRANAC_DESCSCAN: Forma de pagamento: Boleto
FEIRANAC_DESCSCAN: Vencimento: 14/01/2027.
FEIRANAC_GRADE_FED: 3.0|0,00 23,32 0,00 0,00 72,31 0,00
FEIRANAC_GRADE_VAL: 3.0|1.555,00 0,00 0,00 0,00 1.555,00 5,00 dis 77,15
FEIRANAC_GRADE_IBS: 3.0|1.477,25 0,10/0,90 30,00/30,00 1,03 9,31 1.381,62 1.555,00
FEIRANAC_GRADE_FED: 3.5|0,00 23,32 0,00 0,00 72,31 0,00
FEIRANAC_GRADE_VAL: 3.5|1.555,00 0,00 0,00 0,00 1.555,00 5,00 didi 77,15
FEIRANAC_GRADE_IBS: 3.5|1.477,25 0,10/0,90 30,00/30,00 1,03 9,31 1.381,62 1.555,00
FEIRANAC_GRADE_FED: 4.0|0,00 23,32 0,00 0,00 72,31 0,00
FEIRANAC_GRADE_VAL: 4.0|1.555,00 0,00 0,00 0,00 1.555,00 5,00 dig Z14S
FEIRANAC_GRADE_IBS: 4.0|1.477,25 0,10/0,90 30,00/30,00 1,03 9,31 1.381,62 1.555,00
FEIRANAC_ISS_RETIDO: 3.0|77,75
FEIRANAC_ISS_RETIDO: 3.5|77,75
FEIRANAC_ISS_RETIDO: 4.0|77,75
FEIRANAC_ISS_RETIDO: 4.5|77,75
FEIRANAC_ISS_RETIDO: 5.0|77,75
FEIRANAC_FONE_PREST: (75) 3221-1805
FEIRANAC_FONE_TOM: (71) 3535-0565

MUNICÍPIO DE FEIRA DE SANTANA

Secretaria Municipal da Fazenda

Departarmento de Administração Tributária - Endereço: Rua Barão de Cotegipe, nº 764 -

Centro - CEP 44.001-550 - Feira de Santana/BA - Telefone: (75) 3617-2500

NOTA FISCAL DE SERVIÇOS ELETRÔNICA - NFS-e

Emissão (Horário de Brasília) Período de Competência

Município de Prestação do Serviço

imples Nacional
ão

14/12/2026 08:39:20 12/2026 Lajedinho - BA
Reg. Especial Tributação Exigibilidade do ISS
Nenhum Exigivel em Lajedinho
PRESTADOR DE SERVIÇOS
Razão Social
INFRATECH SERVICOS DE ENGENHARIA LTDA
Nome Fantasia Incentivador Cultural
Não
CPF/CNPJ Inscrição Municipal Inscrição Estadual Fone/Fax E-mail
09.029.230/0001-58 602345 (75) 3221-1805 financeiroQinfratech.eng.br
Endereço
RUA CORREDOR DOS ARACAS, 991, Sim - CEP: 44086-690 - Feira de Santana - BA
TOMADOR DE SERVIÇOS

Nome/Razão Social
SINAL CONSTRUTORA LTDA

CPF/CNPJ
33.811.381/0001-48

Inscrição Municipal Inscrição Estadual

026764519 (71) 3535-0565

Endereço
R Z EVANGELINA SIQUEIRA DIAS, 9995 - NOVA POJUCA - CEP; 48120-000 - Pojuca - BA

SERVIÇO PRESTADO
0719 - Acompanhamento e fiscalização da execução de obras de engenharia, arquitetura e urbanismo. CNAE: 7120100.

NBS: 114021500 - CST: 200 - Classificação Tributária: 200052 - Indicador de Operação: 030102.

DESCRIÇÃO DOS SERVIÇOS

Prestação de Serviço: Ensaio de resistência a compressão de concreto.
Taxa Administrativa e Emissão de Laudos.

Obra : 026 CONDER

Período: Outubro/2026

Forma de pagamento: Boleto

Vencimento: 14/01/2027.

Fone/Fax E-mail

sinalconstrutora L988Ggmail.co

N VISTO 7
TRIBUTOS FEDERAIS
INSS (R$) IR (R$) PIS Próprio (R$) COFINS Próprio (R$) PIS/COFINS/CSLL Retido (R$) Outras Retenções (R$)
0,00 23,32 0,00 0,00 72,31 0,00
VALORES
Valor dos Serviços (R$) Deduções (R$) Desc, Cond. (R$) Desc. Incond. (R$) B.C. do ISS (R$) Alíquota ISS (%) ES (R$) ISS Retido (R$)
1.555,00 0,00 0,00 0,00 1.555,00 5,00 digo PEA io)
B.C. do IBS/CBS (R$) Alíquota IBS/CBS (%) Redução IBS/CBS (%) IBS (R$) CBS (R$) Valor Liquifio (R$) Valor Total (R$)
1.477,25 0,10/0,90 30,00/30,00 1,03 9,31 1.881,62 1.555,00
OUTRAS INFORMAÇÕES

“b, aprox. R$ 209,15 Federal € R$ 77,75 Municipal. Fonte: IBPT [ABFBOF]

valor do ISSQN desta NFS-e foi retido pelo Tomador do Serviço. º

onstrução Civil - Endereço da obra: Praça Higino de Oliveira Píínio, 40, Centro - Lajedinho - BA - CEP: 46825-000.
have de Acesso da NFS-e Nacional: 29108001209029230000158202600000115026120417240704

tuação Tributária do PIS/COFINS Próprio: 00 - Nenhum,

po de Retenção do PIS/COFINS/CSLL: 3 - PIS/COFINS/CSLL Retidos.

sualizado em: 14/12/2026 08:39:20 | Para validação desta NfSe acesse: http:/ffeiradesantanaba. webiss. com. br/extemo/nfse/validar
tê NFS-€ é autodeciaratória. Esta NFS-e foi emitida com respaldo no Decreto nº 8.471 de 20 de dezembro de 2011.
'''


TEXTO_1151 = r'''FEIRANAC_CORRECAO: inclinacao=+1.55 riscos=1
FEIRANAC_CHAVE: 29108001209029230000158202600000115126120417242425
FEIRANAC_END_PREST: RUA CORREDOR DOS ARACAS, 991, Sim|44086690|Feira de Santana|BA
FEIRANAC_CNPJ_PREST_SUFIXO: 09029230000158
FEIRANAC_END_TOM: R Z EVANGELINA SIQUEIRA DIAS, 9995 - NOVA POJUCA|48120000|Pojuca|BA
FEIRANAC_CNPJ_TOM_SUFIXO: 33811381000148
FEIRANAC_CNAE: 7120100
FEIRANAC_VALOR_LIQUIDO: 1.323,86
FEIRANAC_SERVICO: SERVIÇO PRESTADO
FEIRANAC_SERVICO: 2719 - Acompanhamento e fiscalização da execução de obras de engenharia, arquitetura e urbanismo. CNAE: 7120100.
FEIRANAC_SERVICO: NBS: 114021500 - CST: 200 - Classificação Tributária: 200052 - Indicador de Operação: 030102.
FEIRANAC_SERVICO: SS rm Err erre Vera msm mms
FEIRANAC_DESC: 'restação de Serviço: Ensaio de resistência a compressão de concreto.
FEIRANAC_DESC: 'axa Administrativa e Emissão de Laudos.
FEIRANAC_DESC: 'eríodo: Novembro/2026
FEIRANAC_DESC: 'orma de pagamento: Boleto |
FEIRANAC_DESC: encimento: 14/01/2027. ! CE RATEIO
FEIRANAC_DESC_CORTADO: 0
FEIRANAC_DESCSCAN: 'restação de Serviço: Ensaio de resistência a compressão de concreto.
FEIRANAC_DESCSCAN_DIVERGENTE: 'restação de Serviço: Ensaio de resistência a compressão de concreto.|'restação de Serviço: Ensaio de resistência a compressão de c / 'restação de Serviço: Ensaio de resistência a compressão de cx / 'restação de Serviço: Ensaio de resistência a compressão de c« / írestação de Serviço: Ensaio de resistência a compressão de c« / “restação de Serviço: Ensaio de resistência a compressão de concreto.
FEIRANAC_DESCSCAN: 'axa Administrativa e Emissão de Laudos.
FEIRANAC_DESCSCAN: bra : 026 CONDER
FEIRANAC_DESCSCAN: 'eríodo: Novembro/2026
FEIRANAC_DESCSCAN: 'orma de pagamento: Boleto
FEIRANAC_DESCSCAN: 'encimento: 14/01/2027.
FEIRANAC_DESCSCAN_DIVERGENTE: 'encimento: 14/01/2027.|'*encimento: 14/01/2027.
FEIRANAC_GRADE_FED: 3.0|0,00 22,35 0,00 0,00 69,29 0,00
FEIRANAC_GRADE_VAL: 3.0|1.490,00 0,00 0,00 0,00 1.490,00 5,00 pás 74,50
FEIRANAC_GRADE_IBS: 3.0|1.415,50 0,10/0,90 30,00/30,00 0,99 8,92 1.323,86 1.490,00
FEIRANAC_GRADE_FED: 3.5|0,00 22,35 0,00 0,00 69,29 0,00
FEIRANAC_GRADE_VAL: 3.5|1.490,00 0,00 0,00 0,00 1.490,00 5,00 tintos 74,50
FEIRANAC_GRADE_IBS: 3.5|1.415,50 0,10/0,90 30,00/30,00 0,99 8,92 1.323,86 1.490,00
FEIRANAC_GRADE_FED: 4.0|0,00 22,35 0,00 0,00 69,29 0,00
FEIRANAC_GRADE_VAL: 4.0|1.490,00 0,00 0,00 0,00 1.490,00 5,00 peão 74,50
FEIRANAC_GRADE_IBS: 4.0|1.415,50 0,10/0,90 30,00/30,00 0,99 8,92 1.323,86 1 490,00
FEIRANAC_ISS_RETIDO: 3.0|74,50
FEIRANAC_ISS_RETIDO: 3.5|74,50
FEIRANAC_ISS_RETIDO: 4.0|74,50
FEIRANAC_ISS_RETIDO: 4.5|74,50
FEIRANAC_ISS_RETIDO: 5.0|74,50
FEIRANAC_FONE_PREST: (75) 3221-1805
FEIRANAC_FONE_TOM: (71) 3535-0565

MUNICÍPIO DE FEIRA DE SANTANA
Secretaria Municipal da Fazenda

Departarmento de Administração Tributária - Endereço: Rua Barão de Cotegipe, nº 764 -
Centro - CEP 44.001-550 - Feira de Santana/BA - Telefone: (75) 3617-2500

NOTA FISCAL DE SERVIÇOS ELETRÔNICA - NFS-e

Emissão (Horário de Brasília) Período de Competência Município de Prestação do Serviço

14/12/2026 08:55:47 12/2026 Lajedinho - BA

Reg. Especial Tributação Exigibilidade do ISS apr

Nenhum Exigivel em Lajedinho há
PRESTADOR DE SERVIÇOS 2! | III

Razão Social

INFRATECH SERVICOS DE ENGENHARIA LTDA

Nome Fantasia

Incentivador Cultural imples Nacional
Não ão
CPF/CNPJ Inscrição Municipal Inscrição Estadual Fone/Fax E-mail
09,029.230/0001-58 602345 (75) 3221-1805 financeiroDinfratech.eng.br
Endereço
RUA CORREDOR DOS. ARACAS, 991, Sim - CEP; 44086-690 - Feira de Santana - BA
TOMADOR DE SERVIÇOS
Nome/Razão Social
SINAL CONSTRUTORA LTDA
CPF/CNPJ Inscrição Municipal Inscrição Estadual Fone/Fax E-mail
33.811.381/0001-48 026764519 (71) 3535-0565 sinalconstrutora 1 988 Ggmail.coi
Endereço

R Z EVANGELINA SIQUEIRA DIAS, 9995 - NOVA POJUCA - CEP: 48120-000 - Pojuca - BA

SERVIÇO PRESTADO
9719 - Acompanhamento e fiscalização da execução de abras de engenharia, arquitetura e urbanismo. CNAE: 7120100.

“BS: 114021500 - CST: 200 - Classificação Tributária: 200052 - Indicador de Operação: 030102.
DESCRIÇÃO DOS SERVIÇOS

*restação de Serviço: Ensaio de resistência a compressão de concreto.
“axa Administrativa e Emissão de Laudos.

bra : 026 CONDER

'eríodo: Novembro/2026

'orma de pagamento: Boleto

'encimento: 14/01/2027.

FRIBUTOS FEDERAIS
INSS (R$) IR (R$) PIS Próprio (R$) COFINS Próprio (R$) PIS/COFINS/CSLL Retido (R$) Outras Retenções (R$)
0,00 22,35 0,00 0,00 69,29 0,00
fALORES
alor dos Serviços (R$) Deduções (R$) Desc. Cond. (R$) Desc. Incond. (R$) B.€. do ISS (R$) Alíquota ISS (%) ISS (R$) ISS Retido (R$)
1.490,00 0,00 0,00 0,00 1.490,00 5,00 asas ago 74,50
B.C. do IBS/CES (R$) Alíquota IBS/CBS (%) Redução IBS/CES (%) IBS (R$) CBS (R$) Valor Líquido (R$) Valor Total (R$)
1.415,50 0,10/0,90 30,00/30,00 0,99 8,92 1.3p3,86 1.490,00
'UTRAS INFORMAÇÕES

2. aprox. R$ 200,40 Federal e R$ 74,50 Municipal. Fonte: IBPT [ABFBOF]
SON ta NFS-e foi retido pelo Tomador do Servico. '

Puf R - Errei da obra: Preta Higino de Oliveira Plínio, 40, Centro - Lajedinho - BA - CEP: 46825-000.

ave de Acesso da NFS-e Nacional: 29108001209029230000158202600000115126120417242425

uação Tributária do PIS/COFINS Próprio; 00 - Nenhum,

o de Retenção do PIS/COFINS/CSLL: 3 - PIS/COFINS/CSLL Retidos.

ralizado em: 14/12/2026 08:55:48 | Para validação desta NFSe acesse: http://feiradesantanaba. webiss. com. br/externo/nfse/validar
» NFS-e é autodeclaratória. Esta NFS-e foi emitida com respaido no Decreto nº 8.471 de 20 de dezembro de 2011
'''


ESPERADO = {
    "1150": dict(numero="2026000001150", emissao="14/12/2026 08:39:20",
                 chave="29108001209029230000158202600000115026120417240704",
                 servicos=1555.00, ir=23.32, pcc=72.31, iss=77.75, liquido=1381.62, periodo="Outubro/2026"),
    "1151": dict(numero="2026000001151", emissao="14/12/2026 08:55:47",
                 chave="29108001209029230000158202600000115126120417242425",
                 servicos=1490.00, ir=22.35, pcc=69.29, iss=74.50, liquido=1323.86, periodo="Novembro/2026"),
}
TEXTOS = {"1150": TEXTO_1150, "1151": TEXTO_1151}
NOTAS = ("1150", "1151")
LAJEDINHO = "2919009"
POJUCA = "2925204"
FEIRA = "2910800"


def _run(monkeypatch, n):
    monkeypatch.setattr(pdf_extractor_mod, "extract_text", lambda path: "")
    monkeypatch.setattr(SPPdfExtractor, "_extract_via_ocr", lambda self: TEXTOS[n])
    notas = SPPdfExtractor(f"tests/dummy_infratech_{n}.pdf").parse_multiple()
    assert len(notas) == 1
    return notas[0]


def _tag(xml, tag, ocorrencia=0):
    import re
    achados = re.findall(rf'<(?:\w+:)?{tag}>([^<]*)</(?:\w+:)?{tag}>', xml)
    return achados[ocorrencia] if len(achados) > ocorrencia else None


@pytest.mark.parametrize("n", NOTAS)
def test_layout(n):
    ext = SPPdfExtractor("tests/dummy.pdf")
    ext.raw_text = TEXTOS[n]
    assert ext._detect_layout() == LAYOUT_FEIRA_NFSE_NACIONAL


@pytest.mark.parametrize("n", NOTAS)
def test_identificacao_emissao_competencia(monkeypatch, n):
    nota, e = _run(monkeypatch, n), ESPERADO[n]
    assert nota.numero == e["numero"]
    # Convenção do layout (decisão do usuário): o código de verificação é a
    # chave NFS-e Nacional validada, não o "EC6E-KPNN"/"6Q8P-NHKD" do selo.
    assert nota.codigo_verificacao == e["chave"]
    # Emissão: linha "Emissão | Competência | Município de Prestação", nunca
    # o "Vencimento: 14/01/2027" da descrição (antes: 2027-01-14 na 1150).
    assert nota.data_emissao.strftime("%d/%m/%Y %H:%M:%S") == e["emissao"]
    assert nota.competencia.strftime("%m/%Y") == "12/2026"


@pytest.mark.parametrize("n", NOTAS)
def test_prestador(monkeypatch, n):
    p = _run(monkeypatch, n).prestador
    assert p.cnpj_cpf == "09029230000158"
    assert p.inscricao_municipal == "602345"
    assert p.razao_social == "INFRATECH SERVICOS DE ENGENHARIA LTDA"
    end = p.endereco
    assert (end.logradouro, end.numero, end.bairro, end.cep) == ("RUA CORREDOR DOS ARACAS", "991", "Sim", "44086690")
    assert (end.municipio, end.uf, end.codigo_municipio) == ("Feira de Santana", "BA", FEIRA)
    assert p.telefone == "(75) 3221-1805"


@pytest.mark.parametrize("n", NOTAS)
def test_tomador(monkeypatch, n):
    t = _run(monkeypatch, n).tomador
    assert t.cnpj_cpf == "33811381000148"
    assert t.razao_social == "SINAL CONSTRUTORA LTDA"
    end = t.endereco
    assert (end.logradouro, end.numero, end.bairro, end.cep) == (
        "R Z EVANGELINA SIQUEIRA DIAS", "9995", "NOVA POJUCA", "48120000")
    assert (end.municipio, end.uf, end.codigo_municipio) == ("Pojuca", "BA", POJUCA)
    assert t.telefone == "(71) 3535-0565"


@pytest.mark.parametrize("n", NOTAS)
def test_valores_e_identidade_do_liquido(monkeypatch, n):
    v, e = _run(monkeypatch, n).valores, ESPERADO[n]
    assert v.valor_servicos == pytest.approx(e["servicos"])
    assert v.base_calculo == pytest.approx(e["servicos"])
    assert v.aliquota == pytest.approx(0.05)
    assert v.valor_deducoes == 0.0
    assert v.desconto_condicionado == 0.0 and v.desconto_incondicionado == 0.0
    # ISS (R$) impresso "*****"; o valor está em "ISS Retido (R$)".
    assert v.valor_iss == pytest.approx(e["iss"])
    assert v.iss_retido is True
    assert v.valor_iss_retido == pytest.approx(e["iss"])
    assert v.valor_ir == pytest.approx(e["ir"])
    # "PIS/COFINS/CSLL Retido" é a retenção combinada; PIS/COFINS "Próprio" não.
    assert v.valor_contribuicoes_sociais_retidas == pytest.approx(e["pcc"])
    assert v.valor_pis == v.valor_cofins == v.valor_csll == 0.0
    assert v.valor_inss == 0.0 and v.outras_retencoes == 0.0
    assert v.valor_liquido_nfse == pytest.approx(e["liquido"])
    assert round(v.valor_servicos - v.valor_ir - v.valor_contribuicoes_sociais_retidas
                 - v.valor_iss_retido, 2) == pytest.approx(v.valor_liquido_nfse)


@pytest.mark.parametrize("n", NOTAS)
def test_servico_incidencia_e_flags(monkeypatch, n):
    nota = _run(monkeypatch, n)
    assert nota.servico_codigo == "0719"
    assert nota.codigo_cnae == "7120100"
    assert nota.municipio_incidencia_override == LAJEDINHO
    assert nota.incentivador_cultural is False
    assert nota.optante_simples_nacional is False


@pytest.mark.parametrize("n", NOTAS)
def test_discriminacao_sem_carimbo(monkeypatch, n):
    d = _run(monkeypatch, n).discriminacao
    assert d.startswith("0719 - Acompanhamento e fiscalização da execução de obras de engenharia, "
                        "arquitetura e urbanismo, CNAE: 7120100. ")
    for trecho in ("Serviço: Ensaio de resistência a compressão de concreto.", "Administrativa e Emissão de Laudos.",
                   ": 026 CONDER", ESPERADO[n]["periodo"], "de pagamento: Boleto", "14/01/2027."):
        assert trecho in d
    for lixo in ("RATEIO", "VISTO", "CC ", " CF", "'", "“", "*", "9719", "2719", "abras"):
        assert lixo not in d


def test_discriminacao_1150_inteira(monkeypatch):
    d = _run(monkeypatch, "1150").discriminacao
    assert d.endswith("Prestação de Serviço: Ensaio de resistência a compressão de concreto. Taxa Administrativa "
                      "e Emissão de Laudos. Obra : 026 CONDER Período: Outubro/2026 Forma de pagamento: Boleto "
                      "Vencimento: 14/01/2027.")


def test_discriminacao_1151_borda_cortada_sem_completar(monkeypatch):
    nota = _run(monkeypatch, "1151")
    # A 1ª letra das linhas ficou fora da imagem: o fiapo sai, nada é completado.
    assert "restação de Serviço" in nota.discriminacao and "Prestação de Serviço" not in nota.discriminacao
    assert any("borda esquerda do scan inclinado" in a for a in nota.avisos)


def test_avisos(monkeypatch):
    assert _run(monkeypatch, "1150").avisos == []
    avisos = _run(monkeypatch, "1151").avisos
    assert any("Item da LC 116" in a and "07.19" in a for a in avisos)
    assert not any("mantid" in a and "zerad" in a for a in avisos)
    assert not any("Feira de Santana/BA" in a for a in avisos)


@pytest.mark.parametrize("n", NOTAS)
def test_xml_abrasf(monkeypatch, n):
    e = ESPERADO[n]
    xml = Abrasf201Transformer().transform(_run(monkeypatch, n))
    assert _tag(xml, "DataEmissao").startswith("2026-12-14T")
    assert _tag(xml, "Competencia") == "2026-12-01"
    assert _tag(xml, "ValorServicos") == f"{e['servicos']:.2f}"
    assert _tag(xml, "ValorIr") == f"{e['ir']:.2f}"
    assert _tag(xml, "OutrasRetencoes") == f"{e['pcc']:.2f}"
    assert _tag(xml, "ValorCsll") == "0.00"
    assert _tag(xml, "BaseCalculo") == f"{e['servicos']:.2f}"
    assert _tag(xml, "ValorIss") == f"{e['iss']:.2f}"
    assert _tag(xml, "ValorIssRetido") == f"{e['iss']:.2f}"
    assert _tag(xml, "IssRetido") == "1"
    assert _tag(xml, "ValorLiquidoNfse") == f"{e['liquido']:.2f}"
    assert _tag(xml, "ItemListaServico") == "0719"
    assert _tag(xml, "CodigoCnae") == "7120100"
    assert _tag(xml, "MunicipioIncidencia") == LAJEDINHO
    assert f"<CodigoMunicipio>{POJUCA}</CodigoMunicipio>" in xml
    assert _tag(xml, "Telefone") == "7532211805"


@pytest.mark.parametrize("n", NOTAS)
def test_xml_conjunto(monkeypatch, n):
    e = ESPERADO[n]
    br = lambda x: f"{x:.2f}".replace(".", ",")  # noqa: E731
    xml = ConjuntoDadosTransformer().transform(_run(monkeypatch, n))
    assert _tag(xml, "ValorServicos") == br(e["servicos"])
    assert _tag(xml, "ValorIr") == br(e["ir"])
    # Conjunto 111: PCC combinada em ValorCsll; ISS retido só com IssRetido 1
    # E ValorIssRetido > 0.
    assert _tag(xml, "ValorCsll") == br(e["pcc"])
    assert _tag(xml, "ValorPis") == "0,00" and _tag(xml, "ValorCofins") == "0,00"
    assert _tag(xml, "OutrasRetencoes") == "0,00"
    assert _tag(xml, "IssRetido") == "1"
    assert _tag(xml, "ValorIssRetido") == br(e["iss"])
    assert _tag(xml, "ValorIss") == br(e["iss"])
    assert _tag(xml, "ValorLiquidoNfse") == br(e["liquido"])
    assert _tag(xml, "ItemListaServico") == "719"
    assert f"<CodigoMunicipio>{LAJEDINHO}</CodigoMunicipio>" in xml


# --- funções puras -------------------------------------------------------

def test_cabecalho_emissao():
    cab = fn.cabecalho_emissao(TEXTO_1150)
    assert cab["emissao"].strftime("%d/%m/%Y %H:%M:%S") == "14/12/2026 08:39:20"
    assert cab["competencia"].strftime("%m/%Y") == "12/2026"
    assert (cab["municipio"], cab["uf"]) == ("Lajedinho", "BA")
    # Rodapé "Visualizado em" e "Vencimento" não têm competência ao lado.
    assert fn.cabecalho_emissao("Vencimento: 14/01/2027.\nsualizado em: 14/12/2026 08:39:20 | Para") is None
    # Competência cortada (foto do template original) -> None (fluxo antigo).
    assert fn.cabecalho_emissao("29/09/2026 08:50:58 09/202 Serviço") is None


def test_municipio_exigibilidade():
    assert fn.municipio_exigibilidade("Nenhum Exigivel em Lajedinho há", "Lajedinho")
    assert not fn.municipio_exigibilidade("Nenhum Exigivel em Feira de Santana", "Lajedinho")
    assert not fn.municipio_exigibilidade("sem o campo", "Lajedinho")


def test_item_lc116_conferido():
    linha = "{} - Acompanhamento e fiscalização da execução de obras de engenharia, arquitetura e urbanismo. CNAE: 7120100."
    assert fn.item_lc116_conferido([linha.format("0719")]) == ("0719", False)
    assert fn.item_lc116_conferido([linha.format("9719")]) == ("0719", True)
    assert fn.item_lc116_conferido([linha.format("2719")]) == ("0719", True)
    # Dígitos finais que não são os do subitem, ou descrição de outro subitem: nada.
    assert fn.item_lc116_conferido([linha.format("0720")]) is None
    assert fn.item_lc116_conferido(["3101 - Serviços técnicos em edificações, eletrônica. CNAE: 4520001."]) is None


def test_sem_residuo_de_borda():
    assert fn.sem_residuo_de_borda("'restação de Serviço") == ("restação de Serviço", True)
    assert fn.sem_residuo_de_borda("“axa Administrativa") == ("axa Administrativa", True)
    assert fn.sem_residuo_de_borda("Obra : 026 CONDER") == ("Obra : 026 CONDER", False)


def test_cauda_do_endereco_tolerante_so_no_modo_corrigido():
    cauda = " - Pojuca - BA | E]"
    assert fn._municipio_uf_da_cauda(cauda) is None
    assert fn._municipio_uf_da_cauda(cauda, tolerante=True) == ("Pojuca", "BA")
    assert fn._municipio_uf_da_cauda(" - Feira de Santana - BA") == ("Feira de Santana", "BA")


def test_grade_valores_com_iss_em_asteriscos():
    linha = "1.490,00 0,00 0,00 0,00 1.490,00 5,00 asas ago 74,50"
    assert fn._campos_da_grade("VAL", linha) == {
        "servicos": "1.490,00", "deducoes": "0,00", "desc_cond": "0,00", "desc_incond": "0,00",
        "bc": "1.490,00", "aliquota": "5,00", "iss_retido": "74,50"}
    # Linha da GM PEÇAS (ISS próprio na 7ª célula): inalterada.
    assert fn._campos_da_grade("VAL", "1.100,00 0,00 0,00 0,00 1.100,00 5,00 55,00 E")["iss"] == "55,00"
    # Rótulo com o "V" cortado pela borda.
    assert "VAL" in fn.linhas_de_grade("alor dos Serviços (R$) Deduções (R$)\n" + linha)


def test_resolver_iss_retido_conferido_por_bc_x_aliquota():
    fontes = [("pagina", {"FED": "0,00 23,32 0,00 0,00 72,31 0,00",
                          "VAL": "1.555,00 0,00 0,00 0,00 1.555,00 5,00 dis 77,15",
                          "IBS": "1.477,25 0,10/0,90 30,00/30,00 1,03 9,31 1.381,62 1.555,00"}),
              ("zoom 3.5", {"FED": "0,00 23,32 0,00 0,00 72,31 0,00",
                            "VAL": "1.555,00 0,00 0,00 0,00 1.555,00 5,00 didi 77,15",
                            "IBS": "1.477,25 0,10/0,90 30,00/30,00 1,03 9,31 1.381,62 1.555,00"})]
    celulas = [(f"iss retido {z}", "77,75") for z in (3.0, 3.5, 4.0)]
    lido, avisos = fn.resolver_valores_grade(fontes, (), celulas)
    assert avisos == []
    assert lido["iss"] == pytest.approx(77.75) and lido["iss_retido"] is True
    assert lido["liquido"] == pytest.approx(1381.62)
    # Só a leitura "77,15" da linha (não fecha B.C. x Alíquota): sem ISS, sem fechamento.
    assert fn.resolver_valores_grade(fontes)[0] is None


def test_rotulo_tributos_tolerante_so_no_modo_corrigido():
    assert fn._rotulo_tributos("TRIBUTOS")
    assert not fn._rotulo_tributos("FRIBUTOS")
    assert fn._rotulo_tributos("FRIBUTOS", tolerante=True)


def test_modo_corrigido_so_no_scan_integro(monkeypatch):
    chamadas = []
    monkeypatch.setattr(fn, "_render", lambda *a: chamadas.append(a))
    pg = fn._pagina_para_recortes(object(), 180, "foto cortada: CRIÇÃO DOS SERVIÇOS")
    assert not pg.corrigida and chamadas == []


# --- recortes reais (imagens das próprias notas) -------------------------

@pytest.mark.parametrize("n,angulo", [("1150", 1.20), ("1151", 1.55)])
def test_inclinacao_medida_na_pagina_real(n, angulo):
    from PIL import Image
    img = Image.open(os.path.join(FIXTURES, f"feira_infratech_{n}_pagina_1x.png"))
    assert fn.estimar_inclinacao(img) == pytest.approx(angulo, abs=0.05)
    assert fn.colunas_de_risco_vertical(img)  # risco do vidro do scanner


@pytest.mark.parametrize("n,liquido", [("1150", "1.381,62"), ("1151", "1.323,86")])
def test_risco_vertical_branqueado_le_o_liquido(n, liquido):
    from PIL import Image
    img = Image.open(os.path.join(FIXTURES, f"feira_infratech_{n}_liquido_3x.png"))
    colunas = fn.colunas_de_risco_vertical(img)
    assert colunas and max(colunas) - min(colunas) <= 4
    pytesseract = pytest.importorskip("pytesseract")
    try:
        fn._ocr_libs()
        pytesseract.get_tesseract_version()
    except Exception:  # noqa: BLE001
        pytest.skip("Tesseract indisponível")
    limpa = pytesseract.image_to_string(fn.sem_riscos_verticais(img, colunas), lang="por", config="--psm 6")
    assert liquido in limpa
