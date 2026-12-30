# -*- coding: utf-8 -*-
r"""NFFS-e de Campo Bom/RS ("NOTA FISCAL FATURA DE SERVIÇOS ELETRÔNICA -
NFFS-e"), escaneada — "STAUMMAQ 1.pdf" pág. 10, nota nº 54381847, TICKET
SOLUCOES HDFGT S.A. (03.506.307/0001-57) -> STAUMMAQ, R$ 149,00, ISS 2%
(R$ 2,98) pelo prestador.

Antes: a página caía na DANFSe v1.0 (pelo "NFS-e Nacional" do cabeçalho) e
o XML saía com valores zerados (aviso "Valor dos serviços extraído como
zero"), item 03115 (default genérico), CodigoMunicipio 4314902 (fallback de
Porto Alegre), a chave nacional como CodigoVerificacao e a discriminação com
o cabeçalho da tabela e lixo de OCR ("Muammere" no 2º item).

`OCR_PAG10` é o retorno REAL de `_ocr_page(9)`; `RECORTES_PAG10` é o retorno
REAL de `nffse_campo_bom.ler_recortes` na mesma página."""
import os

import pytest

from src.extractors import nffse_campo_bom as cb
from src.extractors.pdf_extractor import SPPdfExtractor, LAYOUT_NACIONAL
from src.transformers.abrasf_transformer import Abrasf201Transformer
from src.utils.ibge_resolver import IBGEResolver

OCR_PAG10 = 'Número NFS-e Nacional\n\nMUNICÍPIO DE CAMPO BOM 54381847\nNúmero DPS / Série DPS\nSECRETARIA MUNICIPAL DE FINANÇAS 54417878 / 802\nData Competência\n29/11/2026\n\nNOTA FISCAL FATURA DE SERVIÇOS ELETRÔNICA - NFFS-e Data de Emissão\n\n30/11/2026 07:43\n\nPRESTADOR DE SERVIÇOS\nCNPJ/CPF: 03.506.307/0001-57 Inscrição Estadual: 0190105488 Inscrição Municipal: 11,801\nNome/Razão Social: TICKET SOLUCOES HDFGT S.A.\nNome Fantasia: TICKET LOG\nEndereço: RUA MACHADO DE ASSIS, 50, EDIF 2, SANTA LUCIA, CEP 93711-615\n\nMunicípio: CAMPO BOM / RS Telefone: (51) 3590 7900\nE-mail: Site:\nLOCAL DE TRIBUTAÇÃO RESPONSABILIDADE PELO ISSQN | REGIME TRIBUTÁRIO EXIGIBILIDADE DO ISSQN\nCampo Bom/ RS Prestador de Serviço Regime Geral Normal\nTOMADOR DE SERVIÇOS\nCNPJ/CPF: 02.370.080/0001-00 Inscrição Estadual: 048137340 Inscrição Municipal:\n\nNome/Razão Social: STAUMMAQ SERVICOS TECNICOS AUTOMACAO MOTORES E MAQUINAS LTDA\nEndereço: V URBANA, 1, CIASUL, SIMOES FILHO, CEP 43700-000\n\nMunicípio: SIMOES FILHO / BA País: BRASIL\nE-mail:\nTelefone: >A K\nAGo 9 sto furo\n: FATURAS\nDuplicata Vencimento Valor Duplicata Vencimento Valor\n54417878 08/12/2026 149,00\n: É o DISCRIMINAÇÃO DOS SERVIÇOS a O.\nDescrição L.C. 116 Alíquota (%) Valor Unitário Qtd / Unid Desconto Inc. Valor Serviço ISSQN\n20019 - SISTEMA DE\nABASTECIMENTO 10.05 2,00000000 35,39  4,00/UN 0,00 141,56 2,83\nMuammere 10.05 2,0000000 4,44 1,00/UN 0,00 4,44 0,09\n20019 - TARIFA BANCARIA 10.05 2,00000000 3,00  1,00/UN 0,00 3,00 0,06\nVALOR TOTAL DA NOTA FISCAL: R$ 149,00\nDEMONSTRATIVO DE CÁLCULO\nValor de Serviço Itens Não Tributáveis Desconto Condicional Deduções\n149,00 0,00 0,00 0,00\nRedução na Base de Cálculo “| Valor Aproximado de Tributos Base de Cálculo ISSQN\n0,00 8,84 149,00 2,98\nE! TRIBUTOS FEDERAIS | |\nIRRF - Imposto de Renda Retido na Fonte PIS - Débito Apuração Própria COFINS - Débito Apuração Própria\n0,00 0,00 0,00\nContribuição Previdenciária - Retida Contribuições Sociais - Retidas Descrição das Contribuições Sociais\n0,00 0,00 0 - PIS/COFINS/CSLL Não Retidos\nVALOR LÍQUIDO DA NOTA FISCAL: R$ 149,00\nIBSTCBS |\nMunicípio de Incidência Base de Cálculo IBS Município IBS Estadual Valor CBS\nSIMOES FILHO/BA 146,02 0,00 0,15 1,31\nNBS Classificação tributária Indicador Operação\n\n100301 - Demais serviços, em\n000001 - Situações tributadas |operações onerosas - Local do\n102010000 - Serviços de intermediação na distribuição de mercadorias integralmente pelo IBS e CBS. |domicílio principal do adquirente\nresidente ou domiciliado no País\n\nINFORMAÇÕES ADICIONAIS\nRPS/SERIE: 15367933/F\n\nAUTENTICIDADE\nA autenticidade desta Nota Fiscal de Serviços Eletrônica - NFS-e pode ser verificada no portal do Município no endereço:\n\nhttps://nfse.campobom,rs.gov.br/nfse/consultaExterna/430350630700015790802054417878732107789\nCódigo de Verificação: P7A.FDJ.Q3G\nChave de Acesso: 43-03506307000157-90-802-054417878/732107789\n\nChave de Acesso NFS-e Nacional: 43039051203506307000157000005438184726117321077890\nPágina 1/2\n\n'

RECORTES_PAG10 = {'descricoes': ['Descrição\n20019 - SISTEMA DE\nABASTECIMENTO\n20019 - RECOLHIMENTO DE\nNOTAS\n20019 - TARIFA BANCARIA\n', 'Descrição\n20019 - SISTEMA DE\nABASTECIMENTO\n20019 - RECOLHIMENTO DE\nNOTAS\n20019 - TARIFA BANCARIA\n\n'], 'codigo': ['', 'Código de Verificação: P7A.FDJ.Q3G\n']}


def _parse(monkeypatch, recortes, nome="dummy_campo_bom_54381847.pdf"):
    caminho = f"tests/{nome}"
    with open(caminho, "wb") as f:
        f.write(b"%PDF-1.4")
    monkeypatch.setattr("src.extractors.pdf_extractor.extract_text", lambda path: "")
    monkeypatch.setattr(SPPdfExtractor, "_extract_via_ocr", lambda self: OCR_PAG10)
    monkeypatch.setattr(cb, "ler_recortes", lambda pdf, pagina: recortes)
    try:
        notas = SPPdfExtractor(caminho).parse_multiple()
    finally:
        if os.path.exists(caminho):
            os.remove(caminho)
    assert len(notas) == 1
    return notas[0]


def _xml(nota):
    xml = Abrasf201Transformer().transform(nota)
    return xml.decode("utf-8") if isinstance(xml, bytes) else str(xml)


@pytest.fixture
def nota(monkeypatch):
    return _parse(monkeypatch, RECORTES_PAG10)


def test_layout_continua_nacional_e_template_reconhecido():
    assert SPPdfExtractor("x.pdf")._detect_layout_page(OCR_PAG10) == LAYOUT_NACIONAL
    assert cb.eh_nffse_campo_bom(OCR_PAG10)
    assert not cb.eh_nffse_campo_bom("DANFSe v1.0\nValor do Serviço\nR$ 149,00")


def test_valores_da_grade_do_issqn(nota):
    v = nota.valores
    assert nota.numero == "54381847"
    assert v.valor_servicos == 149.00
    assert v.base_calculo == 149.00  # NÃO a base do IBS/CBS (146,02)
    assert v.aliquota == 0.02
    assert v.valor_iss == 2.98
    assert v.valor_liquido_nfse == 149.00
    assert v.iss_retido is False  # "Responsabilidade pelo ISSQN: Prestador de Serviço"
    assert v.valor_ir == v.valor_inss == v.valor_contribuicoes_sociais_retidas == 0.0
    assert "Valor dos serviços extraído como zero" not in nota.avisos


def test_xml_valores_item_municipio_codigo(nota):
    xml = _xml(nota)
    assert xml.count("<ValorServicos>149.00</ValorServicos>") == 2
    assert xml.count("<BaseCalculo>149.00</BaseCalculo>") == 2
    assert xml.count("<Aliquota>0.02</Aliquota>") == 2
    assert xml.count("<ValorIss>2.98</ValorIss>") == 2
    assert "<ValorLiquidoNfse>149.00</ValorLiquidoNfse>" in xml
    assert "<IssRetido>2</IssRetido>" in xml
    assert "<ItemListaServico>1005</ItemListaServico>" in xml
    assert "<CodigoTributacaoMunicipio>1005</CodigoTributacaoMunicipio>" in xml
    assert "03115" not in xml
    assert "4314902" not in xml
    assert xml.count("<CodigoMunicipio>4303905</CodigoMunicipio>") == 3
    assert "<MunicipioIncidencia>4303905</MunicipioIncidencia>" in xml
    assert "<CodigoVerificacao>P7A.FDJ.Q3G</CodigoVerificacao>" in xml
    assert not any("CAMPO BOM" in a for a in nota.avisos)


def test_discriminacao_itens_legiveis(nota):
    assert nota.discriminacao == (
        "20019 - SISTEMA DE ABASTECIMENTO - 4,00 UN x R$ 35,39 = R$ 141,56 | "
        "20019 - RECOLHIMENTO DE NOTAS - 1,00 UN x R$ 4,44 = R$ 4,44 | "
        "20019 - TARIFA BANCARIA - 1,00 UN x R$ 3,00 = R$ 3,00")
    assert not nota.avisos


def test_sem_releituras_marcador_e_chave_com_aviso(monkeypatch):
    """Sem os recortes (ou com leituras que não conferem): nada inventado —
    marcador na descrição, chave nacional no código de verificação, avisos."""
    n = _parse(monkeypatch, {})
    assert cb.MARCADOR_DESCRICAO_ILEGIVEL in n.discriminacao
    assert "RECOLHIMENTO" not in n.discriminacao
    assert n.codigo_verificacao == "43039051203506307000157000005438184726117321077890"
    assert any("Código de Verificação da NFFS-e" in a for a in n.avisos)
    assert any("Descrição dos itens da NFFS-e" in a for a in n.avisos)
    # valores/item não dependem dos recortes
    assert n.valores.valor_servicos == 149.00 and n.servico_codigo == "1005"


def test_releituras_divergentes_nao_sao_aceitas():
    leituras = ["Descrição\n20019 - SISTEMA DE\nABASTECIMENTO\n20019 - RECOLHIMENTO DE\nNOTAS\n20019 - TARIFA BANCARIA",
                "Descrição\n20019 - SISTEMA DE\nABASTECIMENTO\n20019 - RECOLHIMENTO DE\nNOTOS\n20019 - TARIFA BANCARIA"]
    disc, avisos = cb.discriminacao(OCR_PAG10, leituras)
    assert cb.MARCADOR_DESCRICAO_ILEGIVEL in disc and avisos
    assert cb.codigo_verificacao(OCR_PAG10, ["Código de Verificação: P7A.FDJ.O3G"]) is None


def test_grade_que_nao_fecha_devolve_none():
    quebrado = OCR_PAG10.replace("0,00 8,84 149,00 2,98", "0,00 8,84 146,02 2,98")
    assert cb.valores(quebrado) is None
    # alíquota/ISS de item que não fecha derruba o item da LC 116 também
    assert cb.item_lc116(OCR_PAG10.replace("141,56 2,83", "141,56 2,93")) is None


def test_ibge_campo_bom():
    r = IBGEResolver()
    assert r.extract_and_validate("CAMPO BOM", "RS") == "4303905"
    assert r.aviso_fallback_capital("CAMPO BOM", "RS", "4303905", "prestador") == ""
