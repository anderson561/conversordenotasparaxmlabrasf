# -*- coding: utf-8 -*-
r"""DACTE OS DIGITAL (CT-e OS, Modelo 67) - nota nº 351, série 1, ROTULA CAR
TRANSPORTE LTDA EPP (CNPJ 63.234.405/0001-04) -> TEMIS PROJETOS DE MEIO
AMBIENTE E SUSTENTABILIDADE LTDA, transporte de pessoas Candeias-BA ->
Candeias-BA, R$1.200,00, gerador "Bsoft Internetworks - CT-e Prático"
("CR407 - TRANSPORTE PARA EVENTO 23.11.pdf", 2026-12-30).

Primeiro DACTE OS DIGITAL visto (os anteriores eram todos escaneados): o
`extract_text()` do pdfminer devolve as caixas fora da ordem visual e a
saída sai com vTPrest/vRec 0.00, xDescServ "Não informado", tomador sem
endereço, rota vazia, ICMS90 em vez de ICMS45 (CST 40 impresso), sem
infModal e xObs "RESPONSÁVEL Emitente". Correção: `_parse_dacte_os`
reconstrói o texto por coordenada de caractere na página digital.

Textos abaixo são REAIS, verbatim (só espaços no fim de linha removidos):
`MOCK_PDFMINER` = `pdfminer.high_level.extract_text()`; `MOCK_RECONSTRUIDO`
= `_reconstruir_texto_por_coordenadas()`; `CAIXAS` =
`_ocr_recut_dacte_os_caixas()` (Tesseract). Valores esperados conferidos
contra o texto impresso do PDF.
"""
import pytest
from lxml import etree

from src.extractors import dacte_os_texto as _dacte
from src.extractors.pdf_extractor import SPPdfExtractor
from src.models.cte_os_model import CteOS
from src.transformers.cte_transformer import CteTransformer

NS = {"c": "http://www.portalfiscal.inf.br/cte"}

MOCK_PDFMINER = """\
DECLARO QUE RECEBI OS SERVIÇOS DESTE CONHECIMENTO EM PERFEITO ESTADO PELO QUE DOU POR CUMPRIDO O PRESENTE CONTRATO DE TRANSPORTE

CT-e OS

NOME:

RG:

ASSINATURA / CARIMBO

TÉRMINO DA PRESTAÇÃO - DATA / HORA

INÍCIO DA PRESTAÇÃO - DATA / HORA

DACTE OS
Documento Auxiliar do Conhecimento de Transporte
Eletrônico para Outros Serviços
NÚMERO

FL

MODELO SÉRIE

67

001

000.000.351

1/1

DATA E HORA EMISSÃO
23/11/2026 15:48:46

000.000.351

Nº:
Série:

001

MODAL

RODOVIÁRIO

ROTULA CAR TRANSPORTE LTDA EPP

AV LUIS VIANA SALA 510 TORRE A, 6462, EDF

WALL STREET - PARALELA

CEP: 41730-101, SALVADOR - BA

Fone: (71)99604-7633

WWW.ROTULATUR.COM.BR

CONTATO@ROTULATUR.COM.BR

CNPJ: 63.234.405/0001-04      IE:075542703

TIPO DO CT-E
Normal

TIPO DO SERVIÇO

Transporte de Pessoas

 CFOP - NATUREZA DA OPERAÇÃO

5357 - TRANSP NAO CONTRIBUINTE

Chave de acesso

2926 1163 2344 0500 0104 6700 1000 0003 5110 0000 4248

Consulta de autenticidade no portal nacional do CT-e, no site da Sefaz
Autorizadora, ou em http://www.cte.fazenda.gov.br/portal

PROTOCOLO DE AUTORIZAÇÃO DE USO

329260275296395 23/11/2026 16:19:13

INÍCIO DA PRESTAÇÃO
Candeias - BA

PERCURSO DO VEÍCULO

TÉRMINO DA PRESTAÇÃO
Candeias - BA

TOMADOR/USUÁRIO DO SERVIÇO:

TEMIS PROJETOS DE MEIO AMBIENTE E SUSTENTABILIDADE LTDA

MUNICÍPIO:

Salvador

CEP:

41830-540

ENDEREÇO:

CNPJ/CPF:

RUA TERRITORIO DO AMAPA , Nº 146 CASA 02 - PITUBA
07.345.543/0001-90

069725483

INSC.EST.:

FONE:

EMAIL:

UF:

BA

PAÍS:

Brasil

  QUANTIDADE

0

  DESCRIÇÃO DO SERVIÇO PRESTADO
TRANSPORTE DE PESSOAS

INFORMAÇÕES DA PRESTAÇÃO DO SERVIÇO

NOME
Frete Valor

VALOR NOME

1.200,00

COMPONENTES DO VALOR DA PRESTAÇÃO DE SERVIÇO

VALOR NOME

VALOR NOME

VALOR

VALOR TOTAL DA PRESTAÇÃO DO  SERVIÇO

VALOR A RECEBER

CLASSIFICAÇÃO TRIBUTÁRIA DO SERVIÇO

40 - ICMS ISENÇÃO

BASE DE CÁLCULO

AL ICMS (%) VALOR ICMS

% RED.BC.CÁLC ICMS ST

0,00

0,00

0,00

0,00

INFORMAÇÕES RELATIVAS AO IMPOSTO

INSS

PIS

0,00

COFINS

0,00

IR

0,00

CSLL

0,00

TRANSPORTE DE 20 PASSAGEIROS EM 26/11/2026 DAS 9H AS 12H
 PORTO DE ARATU (CANDEIAS) X MUSEU RECONCAVO WANDERLEY PINHO (CABOTO)
BANCO DO BRASIL
AG 2967-X
CC 18013-0

OBSERVAÇÕES

RESPONSÁVEL
Emitente

NOME DA SEGURADORA

NÚMERO DA APÓLICE

SEGURO DA VIAGEM

TERMO DE AUTORIZAÇÃO DE FRETAMENTO Nº DO REGISTRO ESTADUAL

PLACA DO VEÍCULO RENAVAM DO VEÍCULO

UF DE LICENCIAMENTO DO VEÍCULO

CNPJ/CPF

0000000000000000000001802

63.234.405/0001-04

INFORMAÇÕES ESPECÍFICAS DO MODAL RODOVIÁRIO

USO EXCLUSIVO DO EMISSOR DO CT-e OS

RESERVADO AO FISCO

1.200,00

1.200,00

0,00

0,00

DATA E HORA DA IMPRESSÃO: 23/11/2026 16:19:17

Bsoft Internetworks - CT-e Prático - www.bsoft.com.br
"""

MOCK_RECONSTRUIDO = """\
DECLARO QUE RECEBI OS SERVIÇOS DESTE CONHECIMENTO EM PERFEITO ESTADO PELO QUE DOU POR CUMPRIDO O PRESENTE CONTRATO DE TRANSPORTE
CT-e OS
NOME: TÉRMINO DA PRESTAÇÃO - DATA / HORA
Nº: 000.000.351
RG: INÍCIO DA PRESTAÇÃO - DATA / HORA
ASSINATURA / CARIMBO Série: 001
MODAL
ROTULA CAR TRANSPORTE LTDA EPP DACTE OS
Documento Auxiliar do Conhecimento de Transporte RODOVIÁRIO
AV LUIS VIANA SALA 510 TORRE A, 6462, EDF Eletrônico para Outros Serviços
WALL STREET - PARALELA MODELO SÉRIE NÚMERO FL DATA E HORA EMISSÃO
CEP: 41730-101, SALVADOR - BA 67 001 1/1 23/11/2026 15:48:46
000.000.351
Fone: (71)99604-7633
WWW.ROTULATUR.COM.BR
CONTATO@ROTULATUR.COM.BR
CNPJ: 63.234.405/0001-04      IE:075542703
Chave de acesso
TIPO DO CT-E TIPO DO SERVIÇO 2926 1163 2344 0500 0104 6700 1000 0003 5110 0000 4248
Normal Transporte de Pessoas
Consulta de autenticidade no portal nacional do CT-e, no site da Sefaz
 CFOP - NATUREZA DA OPERAÇÃO Autorizadora, ou em http://www.cte.fazenda.gov.br/portal
5357 - TRANSP NAO CONTRIBUINTE
PROTOCOLO DE AUTORIZAÇÃO DE USO
329260275296395 23/11/2026 16:19:13
INÍCIO DA PRESTAÇÃO PERCURSO DO VEÍCULO TÉRMINO DA PRESTAÇÃO
Candeias - BA Candeias - BA
TOMADOR/USUÁRIO DO SERVIÇO: TEMIS PROJETOS DE MEIO AMBIENTE E SUSTENTABILIDADE LTDA MUNICÍPIO: Salvador CEP: 41830-540
ENDEREÇO: RUA TERRITORIO DO AMAPA , Nº 146 CASA 02 - PITUBA       UF: BA PAÍS: Brasil
CNPJ/CPF: 07.345.543/0001-90  INSC.EST.: 069725483 FONE: EMAIL:
INFORMAÇÕES DA PRESTAÇÃO DO SERVIÇO
  QUANTIDADE  DESCRIÇÃO DO SERVIÇO PRESTADO
0 TRANSPORTE DE PESSOAS
COMPONENTES DO VALOR DA PRESTAÇÃO DE SERVIÇO
NOME VALOR NOME VALOR NOME VALOR NOME VALOR VALOR TOTAL DA PRESTAÇÃO DO  SERVIÇO
Frete Valor 1.200,00
1.200,00
VALOR A RECEBER
1.200,00
INFORMAÇÕES RELATIVAS AO IMPOSTO
CLASSIFICAÇÃO TRIBUTÁRIA DO SERVIÇO BASE DE CÁLCULO AL ICMS (%) VALOR ICMS % RED.BC.CÁLC ICMS ST
40 - ICMS ISENÇÃO 0,00 0,00 0,00 0,00 0,00
INSS PIS COFINS IR CSLL
0,00 0,00 0,00 0,00 0,00
OBSERVAÇÕES
TRANSPORTE DE 20 PASSAGEIROS EM 26/11/2026 DAS 9H AS 12H
 PORTO DE ARATU (CANDEIAS) X MUSEU RECONCAVO WANDERLEY PINHO (CABOTO)
BANCO DO BRASIL
AG 2967-X
CC 18013-0
SEGURO DA VIAGEM
RESPONSÁVEL NOME DA SEGURADORA NÚMERO DA APÓLICE
Emitente
INFORMAÇÕES ESPECÍFICAS DO MODAL RODOVIÁRIO
TERMO DE AUTORIZAÇÃO DE FRETAMENTO Nº DO REGISTRO ESTADUAL PLACA DO VEÍCULO RENAVAM DO VEÍCULO UF DE LICENCIAMENTO DO VEÍCULO CNPJ/CPF
0000000000000000000001802 63.234.405/0001-04
USO EXCLUSIVO DO EMISSOR DO CT-e OS RESERVADO AO FISCO

DATA E HORA DA IMPRESSÃO: 23/11/2026 16:19:17 Bsoft Internetworks - CT-e Prático - www.bsoft.com.br
"""

CAIXAS = {
    'emitente': """\
ROTULA CAR TRANSPORTE LTDA EPP
AV LUIS VIANA SALA 510 TORRE A, 6462, EDF
WALL STREET - PARALELA
Rotula CEP: 41730-101, SALVADOR - BA
Trans porte Fone: (71)99604-7633
WWW.ROTULATUR.COM.BR
CONTATOGROTULATUR.COM.BR
CNPJ: 63.234.405/0001-04 | 1E:075542703
""",
    'tipo_servico': """\
TIPO DO SERVIÇO
Transporte de Pessoas
""",
    'cfop': """\
CFOP - NATUREZA DA OPERAÇÃO
5357 - TRANSP NÃO CONTRIBUINTE
""",
}


def _parse(monkeypatch, tmp_path, digital=True):
    pdf_path = tmp_path / "CR407 - TRANSPORTE PARA EVENTO 23.11.pdf"
    pdf_path.write_bytes(b"%PDF-1.4 dummy")
    monkeypatch.setattr("src.extractors.pdf_extractor.extract_text", lambda path: MOCK_PDFMINER)
    monkeypatch.setattr(SPPdfExtractor, "_extract_via_ocr", lambda self: "")
    monkeypatch.setattr(SPPdfExtractor, "_reconstruir_texto_por_coordenadas",
                        lambda self: MOCK_RECONSTRUIDO if digital else "")
    monkeypatch.setattr(SPPdfExtractor, "_ocr_recut_dacte_os_grade", lambda self: "")
    monkeypatch.setattr(SPPdfExtractor, "_ocr_recut_dacte_os_caixas", lambda self: dict(CAIXAS))
    ex = SPPdfExtractor(str(pdf_path))
    ex._pagina_hint = 1
    notas = ex.parse_multiple()
    assert len(notas) == 1
    assert isinstance(notas[0], CteOS)
    return notas[0]


@pytest.fixture
def nota(monkeypatch, tmp_path):
    return _parse(monkeypatch, tmp_path)


@pytest.fixture
def xml(nota):
    return etree.fromstring(CteTransformer().transform(nota).encode("utf-8"))


def _t(root, caminho):
    el = root.find(caminho, NS)
    return None if el is None else el.text


def test_identificacao_mantida(nota, xml):
    assert nota.chave_acesso == "29261163234405000104670010000003511000004248"
    assert nota.numero == "000000351"
    assert _t(xml, ".//c:ide/c:nCT") == "351"
    assert _t(xml, ".//c:ide/c:serie") == "1"
    assert _t(xml, ".//c:ide/c:dhEmi") == "2026-11-23T15:48:46-03:00"
    assert _t(xml, ".//c:ide/c:CFOP") == "5357"
    assert _t(xml, ".//c:ide/c:tpServ") == "6"
    assert _t(xml, ".//c:ide/c:cMunEnv") == "2927408"
    assert _t(xml, ".//c:infProt/c:nProt") == "329260275296395"
    assert _t(xml, ".//c:infProt/c:dhRecbto") == "2026-11-23T16:19:13-03:00"
    assert _t(xml, ".//c:emit/c:CNPJ") == "63234405000104"
    assert not any("divergente da chave" in a for a in nota.avisos)


def test_rota_candeias_para_candeias(xml):
    ide = xml.find(".//c:ide", NS)
    assert [_t(ide, f"c:{c}") for c in ("cMunIni", "xMunIni", "UFIni", "cMunFim", "xMunFim", "UFFim")] == \
        ["2906501", "Candeias", "BA", "2906501", "Candeias", "BA"]


def test_tomador_endereco_completo_e_ie(xml):
    toma = xml.find(".//c:toma", NS)
    assert _t(toma, "c:CNPJ") == "07345543000190"
    assert _t(toma, "c:IE") == "069725483"
    assert _t(xml, ".//c:ide/c:indIEToma") == "1"
    end = toma.find("c:enderToma", NS)
    assert _t(end, "c:xLgr") == "RUA TERRITORIO DO AMAPA"
    assert _t(end, "c:nro") == "146"
    assert _t(end, "c:xCpl") == "CASA 02"
    assert _t(end, "c:xBairro") == "PITUBA"
    assert _t(end, "c:cMun") == "2927408"
    assert _t(end, "c:xMun") == "Salvador"
    assert _t(end, "c:CEP") == "41830540"
    assert _t(end, "c:UF") == "BA"
    assert toma.find("c:fone", NS) is None and toma.find("c:email", NS) is None


def test_valores_e_componente(xml):
    vp = xml.find(".//c:vPrest", NS)
    assert _t(vp, "c:vTPrest") == "1200.00"
    assert _t(vp, "c:vRec") == "1200.00"
    comps = vp.findall("c:Comp", NS)
    assert [(_t(c, "c:xNome"), _t(c, "c:vComp")) for c in comps] == [("Frete Valor", "1200.00")]


def test_icms_cst_40_em_icms45(xml):
    icms = xml.find(".//c:imp/c:ICMS", NS)
    assert [etree.QName(e).localname for e in icms] == ["ICMS45"]
    assert _t(icms, "c:ICMS45/c:CST") == "40"
    fed = xml.find(".//c:imp/c:infTribFed", NS)
    assert [e.text for e in fed] == ["0.00"] * 5


def test_servico_e_observacoes(xml):
    assert _t(xml, ".//c:infServico/c:xDescServ") == "TRANSPORTE DE PESSOAS"
    assert xml.find(".//c:infServico/c:infQ", NS) is None  # quantidade impressa 0
    assert _t(xml, ".//c:compl/c:xObs") == (
        "TRANSPORTE DE 20 PASSAGEIROS EM 26/11/2026 DAS 9H AS 12H PORTO DE ARATU (CANDEIAS) X MUSEU "
        "RECONCAVO WANDERLEY PINHO (CABOTO) BANCO DO BRASIL AG 2967-X CC 18013-0")


def test_modal_rodoviario_registro_estadual(xml):
    rodo = xml.find(".//c:infCTeNorm/c:infModal/c:rodoOS", NS)
    assert rodo is not None
    assert _t(rodo, "c:NroRegEstadual") == "0000000000000000000001802"
    assert rodo.find("c:TAF", NS) is None


def test_avisos_so_o_crt(nota):
    assert len(nota.avisos) == 1 and nota.avisos[0].startswith("CRT do emitente não impresso")


def test_parse_componentes_ignora_total_solto():
    assert _dacte.parse_componentes(MOCK_RECONSTRUIDO) == [("Frete Valor", 1200.0)]
    assert _dacte.parse_componentes("sem grade") == []


def test_sem_texto_reconstruido_nao_inventa_componente(monkeypatch, tmp_path):
    """Sem a reconstrução por coordenada (ex.: página tratada como escaneada)
    nenhum Comp é emitido e os campos não lidos continuam com aviso."""
    nota = _parse(monkeypatch, tmp_path, digital=False)
    assert nota.componentes == []
    assert any("Valor total da prestação" in a for a in nota.avisos)
