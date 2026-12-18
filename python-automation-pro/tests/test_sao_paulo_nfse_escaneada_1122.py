# -*- coding: utf-8 -*-
r"""São Paulo/SP ESCANEADA (LAYOUT_SAO_PAULO_2) - NFS-e nº 00001122 de
12/11/2026 16:12:16, código XZTG-FN39, ACTUAL VENTURES CONSULTORIA LTDA
(03.645.824/0001-07, IM 4.459.666-9) -> UNIAO PARTICIPACOES LTDA
(27.500.056/0001-61, Feira de Santana/BA) - página 5 de
"NOTAS_DE_PRESTACAO_DE_SERVICOS_UNIAO_PARTICIPACOES_MES_DE_NOVEMBRO_DE_2026.pdf".

Impresso: VALOR TOTAL DO SERVIÇO R$ 17.376,67; deduções 0,00; base
17.376,67; alíquota 5,00%; ISS 868,83 (não retido); grade de retenções
"Contribuição Previdenciária 0,00 | IRRF 260,25 | COFINS 521,30 | PIS/PASEP
112,94 | IPI 0,00" e "Contribuições Sociais - Retidas 808,00 / 3 -
PIS/COFINS/CSLL Retidos"; OUTRAS INFORMAÇÕES (3): PIS e COFINS são os
valores TOTAIS da operação. A discriminação datilografada repete "VALOR BRUTO
- R$ 17.376,67 / IRRF (1,5%) - R$ 260,65 / CSRF (4,65%) - R$ 808,00 / VALOR
LÍQUIDO - R$ 16.308,02" - o líquido só fecha com o IRRF da discriminação
(260,65), não com o da grade (260,25, conferido no recorte da caixa a 600
dpi): por decisão do usuário vale o IRRF da discriminação (260,65, o único
que fecha o líquido impresso), com aviso citando a caixa. Há anotação a caneta no meio do
quadro ("Mandei pra ... valor líquido R$ ..." e "Em mesa distribuída"), que
não faz parte da nota.

Antes: a nota caía em LAYOUT_FEIRA (o nome da cidade do TOMADOR sequestrava a
detecção) e saía com valores zerados, item 3115, endereços sem bairro,
razão do tomador com apóstrofo e discriminação com o manuscrito.

O texto abaixo é o retorno REAL e verbatim do OCR (Tesseract) da página 5,
com as linhas sintéticas dos recortes dedicados (`SP2RET_*`,
`SP2DISC_DATILO`)."""
import os
import xml.etree.ElementTree as ET

import pytest

from src.extractors import sp_discriminacao_datilografada as sp_dat
from src.extractors.pdf_extractor import LAYOUT_FEIRA, LAYOUT_SAO_PAULO_2, SPPdfExtractor
from src.transformers.abrasf_transformer import Abrasf201Transformer
from src.transformers.conjunto_dados_transformer import ConjuntoDadosTransformer

OCR_1122 = "SP2DISC_DATILO: PRESTAÇÃO DE SERVIÇOS - PROPOSTA LOP. Nº010726\nSP2DISC_DATILO: VALOR BRUTO - R$ 17.376,67\nSP2DISC_DATILO: IRRF (1,5%) - R$ 260,65\nSP2DISC_DATILO: CSRF (4,65%) - R$ 808,00\nSP2DISC_DATILO: VALOR LÍQUIDO - R$ 16.308,02\nSP2DISC_DATILO: VENCIMENTO - 16 de novembro de 2026.\nSP2DISC_DATILO: COBRANÇA - Favor creditar o valor líquido dessa nota na conta corrente abaixo:\nSP2DISC_DATILO: Banco Bradesco\nSP2DISC_DATILO: Ag.0134\nSP2DISC_DATILO: Cc.88658-0\nSP2RET_CSLL: 808,00\n\nNúmero da Nota\n00001122\nCódigo de Verificação\nXZTG-FN39\n\n“PREFEITURA DO MUNICÍPIO DE SÃO PAULO 0001122\n\n| SECRETARIA MUNICIPAL DA FAZENDA [ Data e Hora de Emissão\nyu | 12/11/2026 16:12:16\n| ARE NOTA FISCAL ELETRÔNICA DE SERVIÇOS - NFS-e | Código de Verificação |\n20261112U03645824000107 ] XZTG-FN39\nPRESTADOR DE SERVIÇOS\nCPF/CNPJ: 03.645.824/0001-07 Inscrição Municipal: 4.459.666-9\n\n| Nome/Razão Social: ACTUAL VENTURES CONSULTORIA LTDA\n| Endereço: AV BRIGADEIRO FARIA LIMA 2013, ANDAR 11 - JARDIM PAULISTANO - CEP: 01452-001\n| Município: São Paulo UF: SP\n\n——W—[W[WwWwWww—ww—w—[WwW ww —>———>w—[>wWw——>—>—>—>—>—>——>—>—>—>—>—>>—\n| TOMADOR DE SERVIÇOS\n\nNome/Razão Social: UNIAO PARTICIPACOES LTDA\n'CPF/CNPJ: 27.500.056/0001-61 Inscrição Municipal: -—-\n\n| Endereço: Av GETULIO VARGAS 744, 1 andar - CENTRO - CEP: 44001-496\n\n| Município: Feira de Santana UF: BA E-mail: manupaschoalin(Dhotmail.com\n\nINTERMEDIÁRIO DE SERVIÇOS\nCPF/CNPJ: ---- Nome/Razão Social: ---- |\n\nDISCRIMINAÇÃO DE SERVIÇOS |\n\nPRESTAÇÃO DE SERVIÇOS - PROPOSTA LOP. Nº010726\n\nEP voa AU ea À AM\n\nVALOR BRUTO - R$ 17.376,67 . MAG AL a “1\n. ú VAL O e, MtAGIUE À a\n“ paso re dá 1 bd e\nIRRF (1,54) - R$ 260,65 ga LA. Oo o 1 ,\nÍ < O as |\n| Es piê N pot 2 Õ oo WC\n[CSRF (4,65%) - R$ 808,00 Ap. AO o\n\n'VALOR LÍQUIDO - R$ 16.308,02\n[VENCIMENTO - 16 de novembro de 2026.\n| COBRANÇA - Favor creditar o valor líquido dessa nota na conta corrente abaixo:\n\n|Banco Bradesco\n\n|ag.0134\nCc.88658-0 o\nE ARMA AM |\n| |\na sena VALOR TOTAL DO SERVIÇO ='R$17:376,67 o\nContribuição Previdenciária - Retida (R$) | “IRRF (R$) COFINS (R$) | PIS/PASEP (R$) | IPI (RS)\no = 9,00 | 260,25: 521,30 | 112,94 | 0,00\n= Contribuições Sociais - Retdas (R$) o Descrição! Contribuições Sociais - Retidas | TT]\n| 808,00, 3- PIS/COFINS/CSLL Retidos..\n| | Código do Serviço\n| 03654 - Consultoria é assessoria econômica ou financeira. ] o\n| Valor Total das Deduções (R$) | Base de Cálculo (R$) 7 Aliquota (%) Valor do ISS (R$) | Crédito Programa da NFP (R$) |\n| 0,00, 17.376,67, 5, 00%, o 868,83. 0,00\n[o o Município de Prestação do Serviço Número Inscrição da Obra “Valor Aproximado dos Tributos / Fonte. .\n| - |  R$3.016,58 (17, 36%) IBPT |\nOUTRAS INFORMAÇÕES\n\n|(1) Esta NFS-e foi emitida com respaldo na Lei nº 14.097/2005; (2) Data de vencimento do ISS desta NFS-e: 10/12/2026; (3) Informações preenchidas |\n| nos campos de PIS e COFINS são referentes aos valores totais sobre a operação.;\n\n“Página de2\n"

DISCRIMINACAO_ESPERADA = (
    "PRESTAÇÃO DE SERVIÇOS - PROPOSTA LOP. Nº010726 VALOR BRUTO - R$ 17.376,67 "
    "IRRF (1,5%) - R$ 260,65 CSRF (4,65%) - R$ 808,00 VALOR LÍQUIDO - R$ 16.308,02 "
    "VENCIMENTO - 16 de novembro de 2026. COBRANÇA - Favor creditar o valor líquido "
    "dessa nota na conta corrente abaixo: Banco Bradesco Ag.0134 Cc.88658-0")


def _parse_ocr(monkeypatch, texto_ocr):
    caminho = "tests/dummy_sp_1122_ocr.pdf"
    with open(caminho, "wb") as f:
        f.write(b"%PDF-1.4")
    monkeypatch.setattr("src.extractors.pdf_extractor.extract_text", lambda path: "")
    monkeypatch.setattr(SPPdfExtractor, "_extract_via_ocr", lambda self: texto_ocr)
    layouts = []
    parse_orig = SPPdfExtractor.parse

    def _parse(self):
        nota = parse_orig(self)
        layouts.append(self.layout)
        return nota

    monkeypatch.setattr(SPPdfExtractor, "parse", _parse)
    try:
        notas = SPPdfExtractor(caminho).parse_multiple()
    finally:
        if os.path.exists(caminho):
            os.remove(caminho)
    assert len(notas) == 1
    return notas[0], layouts[-1]


def _valores_xml(xml_texto, encoding):
    root = ET.fromstring(xml_texto.encode(encoding))
    for el in root.iter():
        el.tag = el.tag.split('}')[-1]
    return root


def test_texto_real_tem_o_manuscrito_e_a_grade_divergente():
    assert "Feira de Santana" in OCR_1122
    assert "EP voa AU ea À AM" in OCR_1122  # manuscrito lido na página inteira
    assert "VALOR TOTAL DO SERVIÇO ='R$17:376,67" in OCR_1122
    assert "| 0,00, 17.376,67, 5, 00%, o 868,83. 0,00" in OCR_1122
    assert "o = 9,00 | 260,25: 521,30 | 112,94 | 0,00" in OCR_1122
    assert "SP2DISC_DATILO: IRRF (1,5%) - R$ 260,65" in OCR_1122


def test_nota_1122_roteada_para_sao_paulo_escaneada(monkeypatch):
    nfse, layout = _parse_ocr(monkeypatch, OCR_1122)
    assert layout == LAYOUT_SAO_PAULO_2
    assert nfse.numero == "00001122"
    assert nfse.codigo_verificacao == "XZTG-FN39"
    assert nfse.data_emissao.strftime("%d/%m/%Y %H:%M:%S") == "12/11/2026 16:12:16"
    assert nfse.competencia.strftime("%m/%Y") == "11/2026"
    assert nfse.servico_codigo == "03654"


def test_nota_1122_entidades(monkeypatch):
    nfse, _ = _parse_ocr(monkeypatch, OCR_1122)
    p, t = nfse.prestador, nfse.tomador
    assert (p.cnpj_cpf, p.inscricao_municipal, p.razao_social) == (
        "03645824000107", "44596669", "ACTUAL VENTURES CONSULTORIA LTDA")
    e = p.endereco
    assert (e.logradouro, e.numero, e.complemento, e.bairro, e.cep, e.codigo_municipio, e.uf) == (
        "AV BRIGADEIRO FARIA LIMA", "2013", "ANDAR 11", "JARDIM PAULISTANO", "01452001",
        "3550308", "SP")
    assert (t.cnpj_cpf, t.razao_social) == ("27500056000161", "UNIAO PARTICIPACOES LTDA")
    e = t.endereco
    assert (e.logradouro, e.numero, e.complemento, e.bairro, e.cep, e.codigo_municipio, e.uf) == (
        "Av GETULIO VARGAS", "744", "1 andar", "CENTRO", "44001496", "2910800", "BA")


def test_nota_1122_valores(monkeypatch):
    nfse, _ = _parse_ocr(monkeypatch, OCR_1122)
    v = nfse.valores
    assert v.valor_servicos == 17376.67
    assert (v.valor_deducoes, v.base_calculo, v.aliquota, v.valor_iss) == (0.0, 17376.67, 0.05, 868.83)
    assert v.iss_retido is False and v.valor_iss_retido == 0.0
    # PCC combinada (808,00) só no campo combinado; PIS/COFINS do quadro são totais.
    assert v.valor_contribuicoes_sociais_retidas == 808.0
    assert (v.valor_pis, v.valor_cofins, v.valor_csll, v.outras_retencoes) == (0.0,) * 4
    # IRRF: caixa 260,25 x discriminação 260,65 -> vale 260,65 (único que
    # fecha o líquido impresso; decisão do usuário), com aviso; INSS 0,00.
    assert (v.valor_ir, v.valor_inss) == (260.65, 0.0)
    assert v.valor_liquido_nfse == 16308.02
    assert any("a caixa IRRF da grade imprime R$ 260,25" in a
               and "usado o IRRF da discriminação, R$ 260,65" in a and "16.308,02" in a
               for a in nfse.avisos)
    assert "Valor dos serviços extraído como zero" not in nfse.avisos


def test_nota_1122_discriminacao_sem_manuscrito(monkeypatch):
    nfse, _ = _parse_ocr(monkeypatch, OCR_1122)
    assert nfse.discriminacao == DISCRIMINACAO_ESPERADA
    assert any("anotação manuscrita" in a for a in nfse.avisos)
    assert not any("sem leitura confirmada" in a for a in nfse.avisos)


def test_nota_1122_xml_abrasf(monkeypatch):
    nfse, _ = _parse_ocr(monkeypatch, OCR_1122)
    root = _valores_xml(Abrasf201Transformer().transform(nfse), 'utf-8')
    val = next(root.iter('Valores'))
    campos = {c.tag: c.text for c in val}
    assert campos['ValorServicos'] == "17376.67"
    assert campos['BaseCalculo'] == "17376.67"
    assert campos['ValorIss'] == "868.83"
    assert campos['IssRetido'] == "2"
    assert (campos['ValorPis'], campos['ValorCofins'], campos['ValorCsll'],
            campos['ValorInss']) == ("0.00",) * 4
    assert campos['ValorIr'] == "260.65"
    assert campos['OutrasRetencoes'] == "808.00"
    assert next(root.iter('ItemListaServico')).text == "03654"
    assert next(root.iter('Discriminacao')).text == DISCRIMINACAO_ESPERADA


def test_nota_1122_xml_conjunto(monkeypatch):
    nfse, _ = _parse_ocr(monkeypatch, OCR_1122)
    root = _valores_xml(ConjuntoDadosTransformer().transform(nfse), 'iso-8859-1')
    val = next(root.iter('Valores'))
    campos = {c.tag: c.text for c in val}
    assert campos['ValorServicos'] == "17376,67"
    assert campos['ValorCsll'] == "808,00"
    assert (campos['ValorPis'], campos['ValorCofins'], campos['OutrasRetencoes']) == ("0,00",) * 3
    assert campos['ValorIr'] == "260,65"
    assert campos['IssRetido'] == "2"
    assert campos['ValorIss'] == "868,83"
    assert campos['ValorLiquidoNfse'] == "16308,02"
    assert next(root.iter('ItemListaServico')).text == "3654"


def test_irrf_da_grade_que_fecha_e_mantido(monkeypatch):
    # Grade lida igual à discriminação: nada vira sentinela.
    texto = OCR_1122.replace("260,25:", "260,65:").replace("o = 9,00 |", "o = 0,00 |")
    nfse, _ = _parse_ocr(monkeypatch, texto)
    v = nfse.valores
    assert (v.valor_ir, v.valor_inss, v.valor_contribuicoes_sociais_retidas) == (260.65, 0.0, 808.0)
    assert v.valor_liquido_nfse == 16308.02
    assert not any("divergentes entre a grade e a discriminação" in a for a in nfse.avisos)


def test_total_com_dois_pontos_so_vale_se_bater_com_a_base(monkeypatch):
    texto = OCR_1122.replace("='R$17:376,67", "='R$17:976,67")
    nfse, _ = _parse_ocr(monkeypatch, texto)
    assert nfse.valores.valor_servicos == 0.0
    assert "Valor dos serviços extraído como zero" in nfse.avisos


def test_sem_marcas_datilografadas_discriminacao_segue_o_caminho_antigo(monkeypatch):
    sem_marcas = "\n".join(ln for ln in OCR_1122.split("\n")
                           if not ln.startswith(sp_dat.MARCA_LINHA))
    nfse, _ = _parse_ocr(monkeypatch, sem_marcas)
    assert "EP voa AU ea" in nfse.discriminacao
    assert not any("anotação manuscrita" in a for a in nfse.avisos)


def test_votacao_linha_sem_maioria_e_omitida_e_contada():
    leituras = [
        [(10.0, ["VALOR", "BRUTO"]), (40.0, ["CSRF", "(4,65%)"])],
        [(11.0, ["VALOR", "BRUTO"]), (41.0, ["CSRE", "(4,695)"])],
        [(10.5, ["VALOR", "BRUTO"]), (40.5, ["CSRF", "(4,654)"])],
        [(9.5, ["VALOR", "BRUTO"]), (39.5, ["CSRE", "(4,655)"])],
    ]
    linhas, incertas = sp_dat.votar_linhas(leituras, altura_linha=20.0)
    assert linhas == ["VALOR BRUTO"]
    assert incertas == 1
    assert sp_dat.marcas(linhas, incertas).endswith(f"{sp_dat.MARCA_INCERTAS}: 1\n")


def test_votacao_junta_decimal_separado_e_descarta_linha_rara():
    leituras = [
        [(10.0, ["R$", "16.308,", "02"])],
        [(10.0, ["R$", "16.308,02"]), (300.0, ["Mandei"])],
        [(10.0, ["R$", "16.308,02"])],
    ]
    linhas, incertas = sp_dat.votar_linhas(leituras, altura_linha=20.0)
    assert (linhas, incertas) == (["R$ 16.308,02"], 0)


def test_deteccao_sp_digital_com_tomador_de_feira_nao_muda():
    texto = ("PREFEITURA DO MUNICÍPIO DE SÃO PAULO\nNOTA FISCAL ELETRÔNICA DE SERVIÇOS - NFS-e\n"
             "TOMADOR DE SERVIÇOS\nMunicípio: Feira de Santana UF: BA\n")
    ext = SPPdfExtractor.__new__(SPPdfExtractor)
    ext.from_ocr = False
    assert ext._detect_layout_page(texto) == LAYOUT_FEIRA
    ext.from_ocr = True
    assert ext._detect_layout_page(texto) == LAYOUT_SAO_PAULO_2


def test_sem_eco_csrf_na_discriminacao_segue_o_caminho_antigo(monkeypatch):
    # Retenção combinada não confirmada pelo prestador: grade como antes,
    # MAS a linha "Contribuições Sociais - Retidas" declarada "3 -
    # PIS/COFINS/CSLL Retidos" é o único PCC da nota (decisão do usuário
    # 2026-12-16): as caixas PIS/COFINS não saem mais em paralelo à combinada
    # (antes: 112,94 / 521,30 ao lado dos 808,00 - dupla contagem).
    texto = OCR_1122.replace("CSRF", "XXXX")
    nfse, _ = _parse_ocr(monkeypatch, texto)
    v = nfse.valores
    assert v.valor_contribuicoes_sociais_retidas == 0.0
    assert (v.valor_pis, v.valor_cofins, v.valor_csll, v.valor_ir) == (0.0, 0.0, 808.0, 260.25)


def test_total_legivel_zero_nao_usa_releitura_tolerante(monkeypatch):
    texto = OCR_1122.replace("='R$17:376,67", "= R$ 0,00")
    nfse, _ = _parse_ocr(monkeypatch, texto)
    assert (nfse.valores.valor_servicos, nfse.valores.aliquota) == (0.0, 0.0)
