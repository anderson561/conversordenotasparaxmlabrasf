# -*- coding: utf-8 -*-
r"""NFS-e de São Paulo/SP REPRODUZIDA pela Raízen (`LAYOUT_RAIZEN`), nº 4431.

Achado real 2026-12-15 (`RAIZEN 11-2026.pdf`, PDF DIGITAL de 1 página):
RAIZEN COMERCIALIZADORA DE ENERGIA LTDA (52.004.535/0001-34, São Paulo/SP) ->
GUARAJUBA MALLS S/A (24.890.395/0001-03, Camaçari/BA), Referência
outubro/2026, emissão 03/11/2026, código 03115, serviço R$ 2.000,93, ISS 5%
R$ 100,04 NÃO retido, PIS/COFINS/CSLL/IRRF retidos 13,01/60,03/20,01/30,01,
líquido R$ 1.877,87.

Antes: nenhuma marca da cadeia de detecção casava -> LAYOUT_GENERICO ->
"Layout não reconhecido" -> zero notas -> "parece ser baseado em
imagem/scan ou vazio".

`MOCK_PDFMINER` é o `extract_text()` REAL da página (colunas intercaladas);
`SEGMENTOS` são os trechos posicionados REAIS devolvidos por
`raizen_nfse.ler_segmentos` para o mesmo PDF.
"""
import xml.etree.ElementTree as ET
from datetime import datetime

import pytest

from src.extractors import raizen_nfse as _raizen
from src.extractors.pdf_extractor import (
    SPPdfExtractor, LAYOUT_RAIZEN, LAYOUT_SAO_PAULO, LAYOUT_GENERICO,
)
from src.transformers.abrasf_transformer import Abrasf201Transformer
from src.transformers.conjunto_dados_transformer import ConjuntoDadosTransformer

MOCK_PDFMINER = 'NOTA FISCAL ELETRÓNICA DE SERVIÇOS - NFS-e\n\nGUARAJUBA MALLS S/A\n\n            Número da Nota\n\n  Referência:\n\nVencimento:\n\nValor Líquido a pagar:\n\n4431\n\n    outubro/2026\n\n13/11/2026\n\n      Código de Verificação: JDTTQ5IJ\n\n                   Emissão: 03/11/2026\n\nR$ 1.877,87\n\n Valor Total do Serviço: \nR$ 2000,93\n\nTOMADOR DE SERVIÇOS\n\nPRESTADOR DE SERVIÇOS\n\nGUARAJUBA MALLS S/A\nCNPJ:\nInscrição Municipal:\n\nEndereço:\n\nMunicípio:\nE-mail:\n\n24.890.395/0001-03\n----\n  - SN  - GUARAJUBA (MONTE GORDO) - \nCEP: 42840-310\nCamaçari - BA\n----\n\nRAIZEN COMERCIALIZADORA DE ENERGIA LTDA\nCNPJ:\nInscrição Municipal: 7.824.495-1\n\n52.004.535/0001-34\n\nEndereço:\n\nMunicípio:\nE-mail:\n\nAV BRIG FARIA LIMA - 4100 ANDAR 11 - \nITAIM BIBI - CEP: 04538-132\nSão Paulo - SP\n----\n\nCódigo do Serviço:\nDescrição:\n\n03115 - Assessoria ou consultoria de qualquer natureza, não contida em outros itens desta lista.\nGESTAO DADOS MERCADO LIVRE ENERGIA MI - 10/2026 - GUARAJUBA SHOPPING\n\nSERVIÇO PRESTADO\n\nRESUMO FINANCEIRO\n\nOUTRAS INFORMAÇÕES\n\nValor Total do Serviço:\nISS (5,0%):\nPIS Retido (0,65%):\nCOFINS Retido (3,0%):\nCSLL Retido (1,0%):\nIRRF Retido (1,5%):\nValor Líquido a Pagar:\n\nR$ 2.000,93\nR$ 100,04\nR$ 13,01\nR$ 60,03\nR$ 20,01\nR$ 30,01\nR$ 1.877,87\n\n(1) Esta NFS-e foi emitida com respaldo na Lei nº 14.097/2005;\n\n(2) Esta NFS-e substitui o RPS Nº 5041 Série 1, emitido em \n03/11/2026;\n(3) Informações preenchidas nos campos de PIS e COFINS são \nreferentes aos valores totais sobre a operação.\n\nDADOS BANCÁRIOS\n\nContraparte: RAIZEN COMERCIALIZADORA DE ENERGIA LTDA\nCNPJ: 52.004.535/0001-34\nBanco: BANCO SANTANDER (BRASIL) S.A. (Cod. 033)\nAgência: 0285\nConta: 13008809-0\n\nCONSULTA DA  NOTA\n\nQR CODE PIX\n\nIdentificador Nacional: 35261152004535000134800010000044311035503080\nFatura 900713300, RPS: 5041; Série 1, emitido em: 03/11/2026\nEssa é uma nota gerada pela RAÍZEN a partir dos dados disponibilizados no site da prefeitura. Para consultar a nota original acesse:\nhttps://nfe.prefeitura.sp.gov.br/publico/verificacao.aspx\nCódigo de Verificação: JDTTQ5IJ\n\n\x0c'

LARGURA = 595.32001

# (y, x0, texto) - lidos de raizen_nfse.ler_segmentos no PDF real.
SEGMENTOS = [
    (762.3, 242.4, 'NOTA FISCAL ELETRÓNICA DE SERVIÇOS - NFS-e'),
    (739.9, 321.4, 'GUARAJUBA MALLS S/A'),
    (697.7, 75.4, 'Número da Nota'),
    (697.7, 223.1, 'Referência:'),
    (697.7, 345.7, 'Vencimento:'),
    (697.7, 458.0, 'Valor Líquido a pagar:'),
    (670.9, 82.4, '4431'),
    (670.9, 209.2, 'outubro/2026'),
    (670.9, 334.1, '13/11/2026'),
    (670.9, 461.8, 'R$ 1.877,87'),
    (656.6, 465.7, 'Valor Total do Serviço:'),
    (651.3, 51.5, 'Código de Verificação: JDTTQ5IJ'),
    (651.3, 338.8, 'Emissão: 03/11/2026'),
    (645.8, 481.8, 'R$ 2000,93'),
    (602.7, 104.0, 'TOMADOR DE SERVIÇOS'),
    (602.7, 395.3, 'PRESTADOR DE SERVIÇOS'),
    (584.4, 39.5, 'GUARAJUBA MALLS S/A'),
    (584.4, 333.5, 'RAIZEN COMERCIALIZADORA DE ENERGIA LTDA'),
    (572.4, 39.5, 'CNPJ:'),
    (572.4, 118.3, '24.890.395/0001-03'),
    (572.4, 333.5, 'CNPJ:'),
    (572.4, 410.3, '52.004.535/0001-34'),
    (560.5, 39.5, 'Inscrição Municipal:'),
    (560.5, 118.3, '----'),
    (560.5, 333.5, 'Inscrição Municipal:7.824.495-1'),
    (548.9, 121.4, '- SN - GUARAJUBA (MONTE GORDO) -'),
    (548.9, 410.3, 'AV BRIG FARIA LIMA - 4100 ANDAR 11 -'),
    (543.0, 39.5, 'Endereço:'),
    (543.0, 333.5, 'Endereço:'),
    (537.0, 118.3, 'CEP: 42840-310'),
    (537.0, 410.3, 'ITAIM BIBI - CEP: 04538-132'),
    (524.9, 39.5, 'Município:'),
    (524.9, 118.3, 'Camaçari - BA'),
    (524.9, 333.5, 'Município:'),
    (524.9, 410.3, 'São Paulo - SP'),
    (513.0, 39.5, 'E-mail:'),
    (513.0, 118.3, '----'),
    (513.0, 333.5, 'E-mail:'),
    (513.0, 410.3, '----'),
    (471.2, 258.8, 'SERVIÇO PRESTADO'),
    (452.9, 39.5, 'Código do Serviço:'),
    (452.9, 118.3, '03115 - Assessoria ou consultoria de qualquer natureza, não contida em outros itens desta lista.'),
    (441.0, 39.5, 'Descrição:'),
    (441.0, 118.3, 'GESTAO DADOS MERCADO LIVRE ENERGIA MI - 10/2026 - GUARAJUBA SHOPPING'),
    (411.1, 108.2, 'RESUMO FINANCEIRO'),
    (411.1, 399.6, 'OUTRAS INFORMAÇÕES'),
    (392.7, 39.5, 'Valor Total do Serviço:'),
    (392.7, 212.8, 'R$ 2.000,93'),
    (380.9, 39.5, 'ISS (5,0%):'),
    (380.9, 219.5, 'R$ 100,04'),
    (375.2, 333.5, '(1) Esta NFS-e foi emitida com respaldo na Lei nº 14.097/2005;'),
    (369.0, 39.5, 'PIS Retido (0,65%):'),
    (369.0, 223.9, 'R$ 13,01'),
    (357.3, 39.5, 'COFINS Retido (3,0%):'),
    (357.3, 223.9, 'R$ 60,03'),
    (357.3, 333.5, '(2) Esta NFS-e substitui o RPS Nº 5041 Série 1, emitido em'),
    (345.5, 39.5, 'CSLL Retido (1,0%):'),
    (345.5, 223.9, 'R$ 20,01'),
    (345.5, 333.5, '03/11/2026;'),
    (333.6, 39.5, 'IRRF Retido (1,5%):'),
    (333.6, 223.9, 'R$ 30,01'),
    (333.6, 333.5, '(3) Informações preenchidas nos campos de PIS e COFINS são'),
    (321.7, 39.5, 'Valor Líquido a Pagar:'),
    (321.7, 212.6, 'R$ 1.877,87'),
    (321.7, 333.5, 'referentes aos valores totais sobre a operação.'),
    (291.6, 259.7, 'DADOS BANCÁRIOS'),
    (273.5, 188.0, 'Contraparte: RAIZEN COMERCIALIZADORA DE ENERGIA LTDA'),
    (261.6, 247.9, 'CNPJ: 52.004.535/0001-34'),
    (249.7, 202.9, 'Banco: BANCO SANTANDER (BRASIL) S.A. (Cod. 033)'),
    (237.8, 270.6, 'Agência: 0285'),
    (225.8, 261.4, 'Conta: 13008809-0'),
    (210.3, 454.4, 'QRCODE PIX'),
    (183.8, 258.0, 'CONSULTA DA NOTA'),
    (165.5, 157.3, 'Identificador Nacional: 35261152004535000134800010000044311035503080'),
    (153.6, 186.4, 'Fatura 900713300, RPS: 5041; Série 1, emitido em: 03/11/2026'),
    (142.1, 71.9, 'Essa é uma nota gerada pela RAÍZEN a partir dos dados disponibilizados no site da prefeitura. Para consultar a nota original acesse:'),
    (129.8, 198.2, 'https://nfe.prefeitura.sp.gov.br/publico/verificacao.aspx'),
    (117.9, 240.5, 'Código de Verificação: JDTTQ5IJ'),
]


@pytest.fixture
def dummy_path(tmp_path):
    p = tmp_path / "raizen_4431.pdf"
    p.write_bytes(b"%PDF-1.4")
    return str(p)


@pytest.fixture
def nfse(monkeypatch, dummy_path):
    monkeypatch.setattr("src.extractors.pdf_extractor.extract_text", lambda path: MOCK_PDFMINER)
    monkeypatch.setattr(_raizen, "ler_segmentos", lambda path, pagina: (list(SEGMENTOS), LARGURA))
    notas = SPPdfExtractor(dummy_path).parse_multiple()
    assert len(notas) == 1
    return notas[0]


def _tags(xml_text: str, encoding: str):
    root = ET.fromstring(xml_text.encode(encoding))
    return root


def _filho(root, *caminho):
    el = root
    for nome in caminho:
        el = next(e for e in el.iter() if e.tag.split('}')[-1] == nome)
    return el


def _valores(root):
    el = _filho(root, 'Valores')
    return {c.tag.split('}')[-1]: c.text for c in el}


# ---------------------------------------------------------------------------
# Detecção
# ---------------------------------------------------------------------------

def test_deteccao_raizen_antes_de_sao_paulo_e_camacari(dummy_path):
    ex = SPPdfExtractor(dummy_path)
    ex.raw_text = MOCK_PDFMINER
    assert ex._detect_layout() == LAYOUT_RAIZEN
    assert ex._detect_layout_page(MOCK_PDFMINER) == LAYOUT_RAIZEN


def test_deteccao_exige_frase_de_reproducao_e_titulo(dummy_path):
    ex = SPPdfExtractor(dummy_path)
    sem_frase = MOCK_PDFMINER.replace('nota gerada pela RAÍZEN', 'nota')
    assert not _raizen.eh_raizen(sem_frase)
    assert ex._detect_layout_page(sem_frase) != LAYOUT_RAIZEN
    sem_titulo = MOCK_PDFMINER.replace('NOTA FISCAL ELETRÓNICA DE SERVIÇOS - NFS-e', 'DOCUMENTO')
    assert not _raizen.eh_raizen(sem_titulo)
    # O espelho da própria Prefeitura de SP continua no layout de SP.
    assert ex._detect_layout_page("PREFEITURA DO MUNICÍPIO DE SÃO PAULO\nNOTA FISCAL ELETRÔNICA DE SERVIÇOS - NFS-e\n"
                                  "PRESTADOR DE SERVIÇOS\nTOMADOR DE SERVIÇOS\n" + "x" * 60) == LAYOUT_SAO_PAULO


def test_segmentos_agrupam_por_linha_e_vao():
    chars = [(100.0, 10.0, 15.0, 'C'), (100.5, 15.0, 20.0, ':'), (100.2, 60.0, 65.0, '1'),
             (100.2, 65.0, 70.0, '2'), (80.0, 10.0, 15.0, 'X')]
    assert _raizen.agrupar_segmentos(chars) == [(100.5, 10.0, 'C:'), (100.5, 60.0, '12'), (80.0, 10.0, 'X')]


# ---------------------------------------------------------------------------
# Campos
# ---------------------------------------------------------------------------

def test_cabecalho(nfse):
    assert nfse.numero == "4431"
    assert nfse.codigo_verificacao == "JDTTQ5IJ"
    assert nfse.data_emissao == datetime(2026, 11, 3)
    # Referência impressa vence o mês da emissão.
    assert nfse.competencia == datetime(2026, 10, 1)
    assert nfse.pagina_origem == 1


def test_prestador(nfse):
    p = nfse.prestador
    assert p.razao_social == "RAIZEN COMERCIALIZADORA DE ENERGIA LTDA"
    assert p.cnpj_cpf == "52004535000134"
    assert p.inscricao_municipal == "78244951"
    assert p.email is None
    e = p.endereco
    assert (e.logradouro, e.numero, e.complemento, e.bairro) == ("AV BRIG FARIA LIMA", "4100", "ANDAR 11", "ITAIM BIBI")
    assert (e.cep, e.codigo_municipio, e.uf) == ("04538132", "3550308", "SP")


def test_tomador_logradouro_nao_impresso_vira_sentinela_com_aviso(nfse):
    t = nfse.tomador
    assert t.razao_social == "GUARAJUBA MALLS S/A"
    assert t.cnpj_cpf == "24890395000103"
    assert t.inscricao_municipal is None
    assert t.email is None
    e = t.endereco
    assert (e.logradouro, e.numero, e.complemento, e.bairro) == ("Não informado", "SN", None, "GUARAJUBA (MONTE GORDO)")
    assert (e.cep, e.codigo_municipio, e.uf) == ("42840310", "2905701", "BA")
    assert any("Logradouro do tomador" in a for a in nfse.avisos)


def test_servico(nfse):
    assert nfse.servico_codigo == "03115"
    assert nfse.discriminacao == "GESTAO DADOS MERCADO LIVRE ENERGIA MI - 10/2026 - GUARAJUBA SHOPPING"


def test_valores_retencoes_separadas_e_iss_nao_retido(nfse):
    v = nfse.valores
    assert v.valor_servicos == pytest.approx(2000.93)
    assert v.base_calculo == pytest.approx(2000.93)
    assert v.aliquota == pytest.approx(0.05)
    assert v.valor_iss == pytest.approx(100.04)
    assert v.iss_retido is False
    assert v.valor_iss_retido == pytest.approx(0.0)
    # Rótulos "Retido": retenções, apesar da frase padrão SP "(3) ... valores
    # totais sobre a operação" em OUTRAS INFORMAÇÕES.
    assert v.valor_pis == pytest.approx(13.01)
    assert v.valor_cofins == pytest.approx(60.03)
    assert v.valor_csll == pytest.approx(20.01)
    assert v.valor_ir == pytest.approx(30.01)
    assert v.valor_inss == pytest.approx(0.0)
    assert v.valor_contribuicoes_sociais_retidas == pytest.approx(0.0)
    assert v.outras_retencoes == pytest.approx(0.0)
    assert v.valor_liquido_nfse == pytest.approx(1877.87)
    # Conferências fecham: só o aviso do logradouro.
    assert nfse.avisos == [a for a in nfse.avisos if "Logradouro do tomador" in a]
    assert len(nfse.avisos) == 1


def test_conferencia_liquido_que_nao_fecha_gera_aviso():
    segs = [(y, x, t.replace('R$ 30,01', 'R$ 31,01') if y == 333.6 else t) for y, x, t in SEGMENTOS]

    class _Res:
        default_uf = 'BA'

        def extract_and_validate(self, nome, uf, city_hint=None):
            return '0000000'

    nota = _raizen.extrair(segs, LARGURA, _Res(), lambda d: True)
    assert nota.valores.valor_ir == pytest.approx(31.01)
    assert any("não fecha" in a for a in nota.avisos)


def test_conferencia_iss_que_nao_fecha_gera_aviso():
    segs = [(y, x, t.replace('R$ 100,04', 'R$ 110,04') if y == 380.9 else t) for y, x, t in SEGMENTOS]

    class _Res:
        default_uf = 'BA'

        def extract_and_validate(self, nome, uf, city_hint=None):
            return '0000000'

    nota = _raizen.extrair(segs, LARGURA, _Res(), lambda d: True)
    assert any("ISS impresso" in a for a in nota.avisos)


# ---------------------------------------------------------------------------
# XML
# ---------------------------------------------------------------------------

def test_xml_abrasf(nfse):
    root = _tags(Abrasf201Transformer().transform(nfse), 'utf-8')
    tags = {}
    for e in root.iter():  # 1ª ocorrência (o endereço também tem <Numero>)
        tags.setdefault(e.tag.split('}')[-1], e.text)
    assert tags['Numero'] == "4431"
    assert tags['CodigoVerificacao'] == "JDTTQ5IJ"
    assert tags['ItemListaServico'] == "03115"
    assert tags['CodigoTributacaoMunicipio'] == "03115"
    assert tags['Discriminacao'] == "GESTAO DADOS MERCADO LIVRE ENERGIA MI - 10/2026 - GUARAJUBA SHOPPING"
    val = _valores(root)
    assert val['ValorServicos'] == "2000.93"
    assert val['BaseCalculo'] == "2000.93"
    assert val['ValorIss'] == "100.04"
    assert val['IssRetido'] == "2"
    assert val['ValorPis'] == "13.01"
    assert val['ValorCofins'] == "60.03"
    assert val['ValorCsll'] == "20.01"
    assert val['ValorIr'] == "30.01"
    assert val['ValorInss'] == "0.00"
    assert val['OutrasRetencoes'] == "0.00"
    assert tags['ValorLiquidoNfse'] == "1877.87"
    assert tags['Competencia'] == "2026-10-01"
    assert tags['MunicipioIncidencia'] == "3550308"


def test_xml_conjunto_retencoes_separadas(nfse):
    root = _tags(ConjuntoDadosTransformer().transform(nfse), 'iso-8859-1')
    val = _valores(root)
    assert val['ValorServicos'] == "2000,93"
    assert val['ValorPis'] == "13,01"
    assert val['ValorCofins'] == "60,03"
    assert val['ValorCsll'] == "20,01"
    assert val['ValorIr'] == "30,01"
    assert val['OutrasRetencoes'] == "0,00"
    assert val['IssRetido'] == "2"
    assert val['ValorIss'] == "100,04"
    assert val['ValorLiquidoNfse'] == "1877,87"
    tags = {e.tag.split('}')[-1]: e.text for e in root.iter()}
    assert tags['ItemListaServico'] == "3115"
    assert tags['Competencia'].startswith("2026-10-01")


def test_sem_layout_proprio_a_pagina_era_generica(dummy_path, monkeypatch):
    """Documenta a causa da falha: sem o gate da Raízen, a página não casa
    nenhuma marca da cadeia e vira LAYOUT_GENERICO."""
    monkeypatch.setattr(_raizen, "eh_raizen", lambda texto: False)
    ex = SPPdfExtractor(dummy_path)
    assert ex._detect_layout_page(MOCK_PDFMINER) == LAYOUT_GENERICO
