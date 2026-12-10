# -*- coding: utf-8 -*-
r"""Layout `feira_de_santana_nfse_nacional`, variante ESCANEADA sem corte de
borda: NFS-e nº 2026000001349 (impresso "202600 0001349") de Feira de
Santana/BA, GM PEÇAS E SERVIÇOS LTDA (01.020.441/0001-18) -> SINAL
CONSTRUTORA LTDA (33.811.381/0001-48), R$ 1.100,00, emitida 07/12/2026.

Antes: Valor dos Serviços 1045,00 (a "B.C. do IBS/CBS"), B.C./Alíquota/ISS
zerados, IR e PIS/COFINS/CSLL Retido zerados, ItemListaServico 3115 (default),
IncentivadorCultural 1 (o "Sim" de "Simples Nacional") e a discriminação com
lixo do carimbo CC/CF/RATEIO ("=> E", "ee reeeeeooeeeeeme o m").

`TEXTO` é a saída REAL do pipeline (`_extract_via_ocr`) sobre o PDF: linhas
sintéticas FEIRANAC_* dos recortes + leitura de página inteira (que lê o
PIS/COFINS/CSLL Retido 51,15 como "52,15" - resolvido por votação + conferência
Serviços - retenções = Líquido).
"""

import pytest

from src.extractors import feira_nfse_nacional as fn
from src.extractors import pdf_extractor as pdf_extractor_mod
from src.extractors.pdf_extractor import LAYOUT_FEIRA_NFSE_NACIONAL, SPPdfExtractor
from src.transformers.abrasf_transformer import Abrasf201Transformer
from src.transformers.conjunto_dados_transformer import ConjuntoDadosTransformer

TEXTO = r'''FEIRANAC_CHAVE: 29108001201020441000118202600000134926120416546124
FEIRANAC_END_PREST: RUA DOS EXPEDICIONARIOS, 637, PEDRA DO DESCANCO|44007065|Feira de Santana|BA
FEIRANAC_CNPJ_PREST_SUFIXO: 01020441000118
FEIRANAC_END_TOM: RUA Z EVANGELINA SIQUEIRA DIAS, 9995 - NOVA POJUCA|48120000|Pojuca|BA
FEIRANAC_CNPJ_TOM_SUFIXO: 33811381000148
FEIRANAC_CNAE: 4520001
FEIRANAC_VALOR_LIQUIDO: 1.032,35
FEIRANAC_SERVICO: SERVIÇO PRESTADO
FEIRANAC_SERVICO: 3101 - Serviços técnicos em edificações, eletrônica, eletrotécnica, mecânica, telecomunicações e congêneres. CNAE: 4520001.
FEIRANAC_SERVICO: NBS: 114150000 - CST: 200 - Classificação Tributária: 200052 - Indicador de Operação: 100301.
FEIRANAC_DESC: DESMONTAR, LAVAR, MONTAR E TESTAR BOMBA DE ALTA PRESSAO
FEIRANAC_DESC: TESTE COMMON RAIL
FEIRANAC_DESC: LIMPEZA DE FLAUTA ULTRASSOM => E
FEIRANAC_DESC: Retencao IRRF (1,5%): R$ 16,50
FEIRANAC_DESC: ee reeeeeooeeeeeme o m
FEIRANAC_DESC_CORTADO: 0
FEIRANAC_DESCSCAN: DESMONTAR, LAVAR, MONTAR E TESTAR BOMBA DE ALTA PRESSAO
FEIRANAC_DESCSCAN: TESTE COMMON RAIL
FEIRANAC_DESCSCAN: LIMPEZA DE FLAUTA ULTRASSOM
FEIRANAC_DESCSCAN: 053343
FEIRANAC_DESCSCAN_DIVERGENTE: 053343|os3343 / os3348 / osas43
FEIRANAC_DESCSCAN: VENCIMENTO: 06/01/2027 05/02/2027 08/03/2027 06/04/2027
FEIRANAC_DESCSCAN: Retencao IRRF (1,5%): R$ 16,50
FEIRANAC_DESCSCAN: Retencao PIS/COFINS/CSLL (4,65%): R$ 51,15
FEIRANAC_DESCSCAN: Valor Liquido R$ 1.032,35
FEIRANAC_GRADE_FED: 3.0|0,00 16,50 745 33,00 52,15 0,00
FEIRANAC_GRADE_VAL: 3.0|1.100,00 0,00 0,00 0,00 1.100,00 5,00 55,00 E
FEIRANAC_GRADE_IBS: 3.0|1.045,00 0,10/0,90 30,00/30,00 0,73 6,58 1.032,35 1.100,00
FEIRANAC_GRADE_FED: 3.5|0,00 16,50 Aa Ro) 33,00 51,15 0,00
FEIRANAC_GRADE_VAL: 3.5|1.100,00 0,00 0,00 0,00 1.100,00 5,00 55,00 hino
FEIRANAC_GRADE_IBS: 3.5|1.045,00 0,10/0,90 30,00/30,00 0,73 6,58 1.032,35 1.100,00
FEIRANAC_GRADE_FED: 4.0|0,00 16,50 E Ro) 33,00 51,15 0,00
FEIRANAC_GRADE_VAL: 4.0|1.100,00 0,00 0,00 0,00 1.100,00 5,00 55,00 RAGE

MUNICÍPIO DE FEIRA DE SANTANA

Secretaria Municipal da Fazenda
Departarmento de Administração Tributária - Endereço: Rua Barão de Cotegipe,

nº 764 - Centro - CEP 44.001-550 - Feira de Santana/BA - Telefone: (75) 3617-
2500

NOTA FISCAL DE SERVIÇOS ELETRÔNICA - NFS-e
RPS número 4481 Série NFSE emitido em 07/12/2026

Emissão (Horário de Brasília) Período de Competência Município de Prestação do Serviço
07/12/2026 16:59:16 12/2026 Feira de Santana - BA
Reg. Especial Tributação Exigibilidade do ISS
Nenhum Exigivel em Feira de Santana
PRESTADOR DE SERVIÇOS
Razão Social

GM PEÇAS E SERVIÇOS LTDA

Nome Fantasia

Incentivador Cultural Simples Nacional
GM ELETRODIESEL Não Não
CPF/CNPJ Inscrição Municipal Inscrição Estadual Fone/Fax E-mail
01.020.441/0001-18 115959 (75) 3223-1951 rcassielQuol.com.br
Endereço
RUA DOS EXPEDICIONARIOS, 637, PEDRA DO DESCANCO - CEP: 44007-065 - Feira de Santana - BA
TOMADOR DE SERVIÇOS

Nome/ Razão Social
SINAL CONSTRUTORA LTDA

CPF/CNPJ Inscrição Municipal Inscrição Estadual Fone/Fax E-mail
33.811.381/0001-48 (71) 3273-2450 sinalconstrutora 1988 gmail.com
Endereço
RUA Z EVANGELINA SIQUEIRA DIAS, 9995 - NOVA POJUCA - CEP: 48120-000 - Pojuca - BA
SERVIÇO PRESTADO

3101 - Serviços técnicos em edificações, eletrônica, eletrotécnica, mecânica, telecomunicações e congêneres. CNAE: 4520001.

NBS: 114150000 - CST: 200 - Classificação Tributária: 200052 - Indicador de Operação: 100301.
Err

DESMONTAR, LAVAR, MONTAR E TESTAR BOMBA DE ALTA PRESSAO
TESTE COMMON RAIL

LIMPEZA DE FLAUTA ULTRASSOM

053343

VENCIMENTO: 06/01/2027 05/02/2027 08/03/2027 06/04/2027
Retencao IRRF (1,5%): R$ 16,50

Retencao PIS/COFINS/CSLL (4,65%): R$ 51,15

Valor Liquido R$ 1.032,35

INSS (R$) IR (R$) PIS Próprio (R$) COFINS Próprio (R$) PIS/COFINS/CSLL Retido (R$) Outras Retenções (R$)
0,00 16,50 7As 33,00 52,15 0,00
VALORES

Valor dos Serviços (R$) Deduções (R$) Desc. Cond. (R$) Desc. Incond. (R$)B.C. do ISS (R$) Alíquota ISS (%) ISS (R$) ISS Retido (R$)

1.100,00 0,00 0,00 0,00 1.100,00 5,00 55,00 E

B.C. do IBS/CES (R$) Alíquota IBS/CBS (%) Redução IBS/CBS (%) IBS (R$) CBS (R$) Valor Líquido (R$) Valor Total (R$)

1.045,00 0,10/0,90 30,00/30,00 0,73 6,58 1.032,35 1.100,00

O
OUTRAS INFORMAÇÕES

Trib. aprox. R$ 147,95 Federal e R$ 55,00 Municipal. Fonte: IBPT [ABFBOF]

Chave de Acesso da NFS-e Nacional: 29108001201020441000118202600000134926120416546124
Situação Tributária do PIS/COFINS Próprio: 01 - Operação Tributável com Alíquota Básica.

Tipo de Retenção do PIS/COFINS/CSLL: 3 - PIS/COFINS/CSLL Retidos.

Visualizado em: 07/12/2026 17:00:16 | Para validação desta NFSe acesse: http://feiradesantanaba. webiss. com. br/externo/nfs: e/validar
Esta NFS-e é autodeciaratória. Esta NFS-e foi emitida com respaldo no Decreto nº 8.471 de 20 de dezembro de 2011.'''


def _run(monkeypatch, texto=TEXTO):
    monkeypatch.setattr(pdf_extractor_mod, "extract_text", lambda path: "")
    monkeypatch.setattr(SPPdfExtractor, "_extract_via_ocr", lambda self: texto)
    notas = SPPdfExtractor("tests/dummy_gm_pecas_1349.pdf").parse_multiple()
    assert len(notas) == 1
    return notas[0]


def _tag(xml, tag):
    import re
    m = re.search(rf'<(?:\w+:)?{tag}>([^<]*)</(?:\w+:)?{tag}>', xml)
    return m.group(1) if m else None


def test_layout(monkeypatch):
    ext = SPPdfExtractor("tests/dummy.pdf")
    ext.raw_text = TEXTO
    assert ext._detect_layout() == LAYOUT_FEIRA_NFSE_NACIONAL


def test_identificacao_inalterada(monkeypatch):
    n = _run(monkeypatch)
    assert n.numero == "2026000001349"
    assert n.data_emissao.strftime("%d/%m/%Y %H:%M:%S") == "07/12/2026 16:59:16"
    assert n.competencia.strftime("%m/%Y") == "12/2026"
    assert n.prestador.cnpj_cpf == "01020441000118"
    assert n.prestador.inscricao_municipal == "115959"
    assert n.tomador.cnpj_cpf == "33811381000148"
    assert n.codigo_cnae == "4520001"


def test_valores(monkeypatch):
    v = _run(monkeypatch).valores
    assert v.valor_servicos == pytest.approx(1100.00)
    assert v.base_calculo == pytest.approx(1100.00)
    assert v.aliquota == pytest.approx(0.05)
    assert v.valor_iss == pytest.approx(55.00)
    # ISS Retido impresso "*****"; o Líquido não deduz o ISS
    # (1100 - 16,50 - 51,15 = 1032,35): não retido.
    assert v.iss_retido is False
    assert v.valor_iss_retido == 0.0
    assert v.valor_ir == pytest.approx(16.50)
    # retenção COMBINADA, não PIS/COFINS "Próprio" (7,15/33,00)
    assert v.valor_contribuicoes_sociais_retidas == pytest.approx(51.15)
    assert v.valor_pis == v.valor_cofins == v.valor_csll == 0.0
    assert v.valor_inss == 0.0 and v.outras_retencoes == 0.0
    assert v.valor_liquido_nfse == pytest.approx(1032.35)


def test_item_incentivador_simples(monkeypatch):
    n = _run(monkeypatch)
    assert n.servico_codigo == "3101"
    assert n.incentivador_cultural is False
    assert n.optante_simples_nacional is False


def test_discriminacao_sem_lixo_do_carimbo(monkeypatch):
    n = _run(monkeypatch)
    d = n.discriminacao
    assert d.startswith("3101 - Serviços técnicos em edificações, eletrônica, eletrotécnica, "
                        "mecânica, telecomunicações e congêneres, CNAE: 4520001. ")
    for trecho in ("DESMONTAR, LAVAR, MONTAR E TESTAR BOMBA DE ALTA PRESSAO TESTE COMMON RAIL "
                   "LIMPEZA DE FLAUTA ULTRASSOM",
                   "VENCIMENTO: 06/01/2027 05/02/2027 08/03/2027 06/04/2027",
                   "Retencao IRRF (1,5%): R$ 16,50",
                   "Retencao PIS/COFINS/CSLL (4,65%): R$ 51,15",
                   "Valor Liquido R$ 1.032,35"):
        assert trecho in d
    assert d.endswith("Valor Liquido R$ 1.032,35")
    for lixo in ("=>", "reeee", "RATEIO", "VISTO"):
        assert lixo not in d
    # "OS3343" impresso; o OCR diverge (053343/os3343): leitura majoritária + aviso
    assert any("leituras divergentes" in a and "053343" in a for a in n.avisos)


def test_avisos_sem_falso_corte_de_borda(monkeypatch):
    avisos = " ".join(_run(monkeypatch).avisos)
    assert "fora do enquadramento" not in avisos
    assert "não são lidas" not in avisos
    assert "mantidos zerados" not in avisos


def test_xml_abrasf(monkeypatch):
    xml = Abrasf201Transformer().transform(_run(monkeypatch))
    assert _tag(xml, "ValorServicos") == "1100.00"
    assert _tag(xml, "ValorIr") == "16.50"
    assert _tag(xml, "OutrasRetencoes") == "51.15"
    assert _tag(xml, "ValorIss") == "55.00"
    assert _tag(xml, "BaseCalculo") == "1100.00"
    assert _tag(xml, "IssRetido") == "2"
    assert _tag(xml, "ValorLiquidoNfse") == "1032.35"
    assert _tag(xml, "ItemListaServico") == "3101"


def test_xml_conjunto(monkeypatch):
    xml = ConjuntoDadosTransformer().transform(_run(monkeypatch))
    assert _tag(xml, "ValorServicos") == "1100,00"
    assert _tag(xml, "ValorIr") == "16,50"
    assert _tag(xml, "ValorCsll") == "51,15"
    assert _tag(xml, "ValorPis") == "0,00"
    assert _tag(xml, "ValorCofins") == "0,00"
    assert _tag(xml, "OutrasRetencoes") == "0,00"
    assert _tag(xml, "IssRetido") == "2"
    assert _tag(xml, "ValorIss") == "55,00"
    assert _tag(xml, "BaseCalculo") == "1100,00"
    assert _tag(xml, "ValorLiquidoNfse") == "1032,35"
    assert _tag(xml, "ItemListaServico") == "3101"
    assert _tag(xml, "IncentivadorCultural") == "2"
    assert _tag(xml, "OptanteSimplesNacional") == "2"


# --- funções puras -------------------------------------------------------

_FONTES = [
    ("pagina", {"FED": "0,00 16,50 7As 33,00 52,15 0,00",
                "VAL": "1.100,00 0,00 0,00 0,00 1.100,00 5,00 55,00 E",
                "IBS": "1.045,00 0,10/0,90 30,00/30,00 0,73 6,58 1.032,35 1.100,00"}),
    ("zoom 3.0", {"FED": "0,00 16,50 745 33,00 52,15 0,00",
                  "VAL": "1.100,00 0,00 0,00 0,00 1.100,00 5,00 55,00 E",
                  "IBS": "1.045,00 0,10/0,90 30,00/30,00 0,73 6,58 1.032,35 1.100,00"}),
    ("zoom 3.5", {"FED": "0,00 16,50 Aa Ro) 33,00 51,15 0,00",
                  "VAL": "1.100,00 0,00 0,00 0,00 1.100,00 5,00 55,00 hino"}),
    ("zoom 4.0", {"FED": "0,00 16,50 E Ro) 33,00 51,15 0,00"}),
]


def test_resolver_valores_grade_vota_e_confere():
    lido, avisos = fn.resolver_valores_grade(_FONTES)
    assert avisos == []
    assert lido["pcc"] == pytest.approx(51.15)  # 52,15 não fecha o Líquido
    assert lido["iss_retido"] is False


def test_resolver_sem_combinacao_unica_devolve_none():
    # empate 51,15 x 52,15 com o Líquido ilegível: nada fecha -> caminho antigo
    fontes = [(n, {k: v for k, v in f.items() if k != "IBS"}) for n, f in _FONTES]
    assert fn.resolver_valores_grade(fontes)[0] is None


def test_resolver_aliquota_acima_do_teto_nao_e_aceita():
    fontes = [(n, dict(f, VAL=f["VAL"].replace("5,00 55,00", "6,00 66,00"))) if "VAL" in f else (n, f)
              for n, f in _FONTES]
    lido, avisos = fn.resolver_valores_grade(fontes)
    assert lido["aliquota"] == 0.0 and lido["iss"] == 0.0
    assert avisos


def test_iss_retido_quando_o_liquido_o_deduz():
    fontes = [(n, dict(f, IBS=f["IBS"].replace("1.032,35", "977,35"))) if "IBS" in f else (n, f)
              for n, f in _FONTES]
    lido, _ = fn.resolver_valores_grade(fontes)
    assert lido["iss_retido"] is True and lido["liquido"] == pytest.approx(977.35)


def test_recortes_novos_so_no_scan_sem_corte():
    assert fn.scan_sem_corte({"DESC_CORTADO": ["0"]})
    assert not fn.scan_sem_corte({"DESC_CORTADO": ["1"]})
    assert not fn.scan_sem_corte({})
