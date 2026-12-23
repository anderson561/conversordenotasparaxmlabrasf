# -*- coding: utf-8 -*-
r"""Scan2026-12-17_083635.pdf - páginas 2 e 3 (achado real 2026-12-17).

Pág. 2 - NFS-e Salvador/BA nº 00008799 de 03/11/2026 18:22:50, código
JGIS-SVSP, NORTE SOLUCOES CONTABEIS SOCIEDADE SIMPLES (49.586.312/0001-18,
IM 00.939.334/001-40, Rua Politeama 48, EDIF AGENOR CERQUEIRA SALA, Centro,
Salvador) -> RG RESTAURANTE LTDA (23.918.316/0001-62, Camaçari/BA). Serviços
R$ 1.621,00; "Nota Salvador emitida por Sociedade de Uniprofissionais": Base
de Cálculo, Alíquota e ISS impressos como "*". A leitura de página inteira
embaralhava o quadro do prestador (CNPJ "49.596..." reprovado no DV, razão
social do tomador emendada, IM destruída, "Rua Politeama 48" perdido) - o
quadro é relido isolado e votado (`salvador_prestador_recorte`).

Pág. 3 - NFS-e São Paulo nº 1088438 de 09/11/2026 18:00:00, código 4ITZ5BMD
(sem hífen), SKYTEF SOLUÇÕES EM CAPTURA DE TRANSAÇÕES LTDA
(04.988.631/0001-11) -> RG RESTAURANTE LTDA. Template da Prefeitura impresso
pelo sistema do emitente: caía em LAYOUT_SP_SKYTEF (a fatura Qive) pelo CNPJ.
Serviços R$ 110,00; base 110,00; alíquota 2,90%; ISS 3,19 (não retido);
código do serviço 02800. Anotações a caneta ("OK", "8850 TAD 0SAF0 8MJo",
"V") não fazem parte da nota.

Os textos abaixo são a saída REAL do `_ocr_page` desta branch para as duas
páginas (com as linhas sintéticas dos recortes); as leituras do bloco do
prestador da pág. 2 são as 12 leituras reais do recorte.
"""
import os
import xml.etree.ElementTree as ET

from src.extractors import salvador_prestador_recorte as ssa_prest
from src.extractors import sp_discriminacao_datilografada as sp_dat
from src.extractors import sp_skytef_prefeitura as skytef
from src.extractors.pdf_extractor import (
    LAYOUT_SALVADOR, LAYOUT_SAO_PAULO_2, LAYOUT_SP_SKYTEF, SPPdfExtractor)
from src.transformers.abrasf_transformer import Abrasf201Transformer
from src.transformers.conjunto_dados_transformer import ConjuntoDadosTransformer

OCR_P2_ANTES_DO_RECORTE = 'BASE_CALCULO_RECUPERADA: 0,00\nTOMADOR DE SERVIÇOS ! ADQUIRENTE\n\nNome/Razão Social\n\nRG RESTAURANTE LTDA\n\nCPF/CNPJ inscrição Municipal\n23.918.316/0001-62 ram\n\nEndereço\n\nBVD SHOPPING CAMACARI 0, LOJA 2002 INDUSTRIAL - Camaçari - CEP: 42800-970/BA\n\n\nNúmero da Nota:\n00008799\n\nNúmero da Nota:\n00008799\nData e Hora de Emissão\n\n| 03/11/2026 18:22:50\n\nCódigo de Verificação:\nJGIS-SVSP\n\ndor\n\nPREFEITURA MUNICIPAL DO SALVADOR E\n\nSECRETARIA MUNICIPAL DA FAZENDA Data e Hora de Emissão:\n03/11/2026 18:22:50\n\nNOTA FISÇAL DE SERVIÇOS ELETRÔNICA - Nota Salvador Soma dep orificação:\n\nSérie emitido em 03/11/\nPRESTADOR DE SERVIÇOS\n\nCPF/CNPJ Inscrição Mi\n49.596.312/0001-18 00.936 S34100 140.\nNome/Razão Social\nNORTE SOLUCOES CONTABEIS SOCIEDADE SIMPLES\nNome/Razão Social\nRG RESTAURANTE LTDA\nEndereço\n+ EDIF AGENOR CERQUEIRA SALA - CENTRO - Salvador - CEP: 40020-605 - BA\n\nNome/Razão Social\n\nRG RESTAURANTE LTDA\n\nCPF/CNPJ Inscrição Munic\n23.918.316/0001-52 ele a\nEndereço\n\nBVD SHOPPING CAMACARI 0, LOJA 2002 INDUSTRIAL - Camaçari - CEP: 42800-970/BA\n\nDISCRIMINAÇÃO DOS SERVIÇOS\nHONORARIOS DE SERVICOS DE CONTABILIDADE\n\nVALOR TOTAL DA NOTA = R$1.621,00\n\nCNAE\n6920601 - Atividades de contabilidade\n\nItem da Lista de Serviços\n01719 - Contabilidade, inclusive serviços técnicos e auxiliares.\nValor Total das Deduções (R$) Base de Cálculo (R$) É um 1%) joga do ISS (R$) [eso Nota Salvador (R$)\n0,00 É hi 0,00\n\nValor INSS (R$) Valor PIS (R$) Valor COFINS (R$) | Valor IR (R$) o) E Sociais [outras Retenções (R$)| Valor Liquido (R$)\n\n0,00 0,00 0,00 0,00 0,00 o 0,00 1.621,00\nAlíquota TBS (%) Valor 85 (R$) Alíquota CÊS (%) | Valor CES (R$)\n\n0,07 143 Ê\n\n083\n\nOUTRAS INFORMAÇÕES\n\n- Esta Nota Salvador foi emitida com respaldo na Lei 7 186/2006\n\n- Esta Nota Salvador substitui o RPS Nº 7859 Série 001, emitido em 03/11/2026\n\n- Nota Salvador emitida por Sociedade de Umprofisstonais\n\n- COMPETÊNCIA: 11/2026 (més/ano)\n\n- Código de Tributação do Município 1719-0/01 - Contabilidade, inclusive sermços técnicos e auxihares\n\n- Os valores de PIS/COFINS referem-se aos Valores de Apuração Própnia, conforme Nota Técnica nº 07 do IBS/CBS\n\n'

LEITURAS_BLOCO_PRESTADOR_P2 = ['PRESTADOR DE SERVIÇOS\n\nCPF/CNPJ Inscrição Municipal\n\n49.686.312/0001-18 00,939.334/001-40\n\nNome/Razão Social\n\nNORTE SOLUCOES CONTABEIS SOCIEDADE SIMPLES\n\nEndereço:\n\nRua Politeama 48 , EDIF AGENOR CERQUEIRA SALA - CENTRO - Salvador - CEP: 40020-605 - BA\nE-mail\n\nfinanceirofdnorte-contabil. com\n', 'PRESTADOR DE SERVICOS\n\nCPF/CNPJ Inscrig¢éo Municipal\n\n49.586.312/0001-18 00,939.334/001-40\n\nNome/Razao Social\n\nNORTE SOLUCOES CONTABEIS SOCIEDADE SIMPLES\n\nEnderego:\n\nRua Politeama 48 , EDIF AGENOR CERQUEIRA SALA- CENTRO - Salvador - CEP: 40020-605 - BA\nE-mail\n\nfinanceiro@norte-contabil.com\n', 'PRESTADOR DE SERVIÇOS\n\nCPF/CNPJ Inscrição Municipal\n\n49.686.312/0001-18 00.939.334/001 -40\n\nNome/Razão Social\n\nNORTE SOLUCOES CONTABEIS SOCIEDADE SIMPLES\n\nEndereço:\n\nRua Politeama 48 , EDIF AGENOR CERQUEIRA SALA - CENTRO - Salvador - CEP: 40020-605 - BA\nE-mail\n\n', 'PRESTADOR DE SERVICOS\n\nCPF/CNPJ Inscrig¢éo Municipal\n\n49.586.312/0001-18 00,939.334/(001-40\n\nNome/Razao Social\n\nNORTE SOLUCOES CONTABEIS SOCIEDADE SIMPLES\n\nEnderego:\n\nRua Politeama 48 , EDIF AGENOR CERQUEIRA SALA- CENTRO - Salvador - CEP: 40020-605 - BA\nE-mail\n\n', 'PRESTADOR DE SERVIÇOS\n\nCPF/CNPJ inscrição Municipal\n\n49.686.312/0001-18 00.939.334/001 -40\n\nNome/Razão Social\n\nNORTE SOLUCOES CONTABEIS SOCIEDADE SIMPLES\n\nEndereço:\n\nRua Politeama 48 |, EDIF AGENOR CERQUEIRA SALA - CENTRO - Salvador - CEP: 40020-605 - BA\nE-mail\n\nfinanceiroQdnorte-contabil. com\n', 'PRESTADOR DE SERVICOS\n\nCPF/CNPJ Inscri¢a@o Municipal\n\n49.586.312/0001-18 00.939.334/004 46\n\nNome/Razao Social\n\nNORTE SOLUCOES CONTABEIS SOCIEDADE SIMPLES\n\nEnderego:\n\nRua Politeama 48 , EDIF AGENOR CERQUEIRA SALA- CENTRO - Salvador - CEP: 40020-605 - BA\nE-mail\n\nfinanceiro@norte-contabil.com\n', 'PRESTADOR DE SERVIÇOS\n\nCPF/CNPJ inscrição Municipal\n\n49.586.312/0001-18 00.939.334/001 -40\n\nNome/Razão Social\n\nNORTE SOLUCOES CONTABEIS SOCIEDADE SIMPLES\n\nEndereço:\n\nRua Politeama 48 , EDIF AGENOR CERQUEIRA SALA - CENTRO - Salvador - CEP: 40020-605 - BA\nE-mail\n\n', 'PRESTADOR DE SERVICOS\n\nCPF/CNPJ Inscri¢a@o Municipal\n\n49.586.312/0001 -18 00.939.334/001 40\n\nNome/Razao Social\n\nNORTE SOLUCOES CONTABEIS SOCIEDADE SIMPLES\n\nEnderego:\n\nRua Politeama 48 ,EDIF AGENOR CERQUEIRA SALA- CENTRO - Salvador - CEP: 40020-605 - BA\nE-mail\n\n', 'PRESTADOR DE SERVIÇOS\n\nCPF/CNPJ: inscrição Municipal\n\n49.596.312/0001-18 00,939.334/001 -40\n\nNome/Razão Social\n\nNORTE SOLUCOES CONTABEIS SOCIEDADE SIMPLES\n\nEndereço:\n\nRua Politeama 48 |, EDIF AGENOR CERQUEIRA SALA - CENTRO - Salvador - CEP: 40020-605 - BA\nE-mail\n\nfinanceiroddnorte-contabil. com\n', 'PRESTADOR DE SERVICOS\n\nCPF/CNP J: inscri¢ao Municipal\n\n49.586.312/0001-18 00,939.334/004 40\n\nNome/Razao Social\n\nNORTE SOLUCOES CONTABEIS SOCIEDADE SIMPLES\n\nEnderego:\n\nRua Politeama 48 ,EDIF AGENOR CERQUEIRA SALA- CENTRO - Salvador - CEP: 40020-605 - BA\nE-mail\n\nfinanceiro@norte-contabil.com\n', 'PRESTADOR DE SERVIÇOS\n\nCPF/CNPJ: inscrição Municipal\n\n49.686.312/0001-18 00.939.334/001 -40\n\nNome/Razão Social\n\nNORTE SOLUCOES CONTABEIS SOCIEDADE SIMPLES\n\nEndereço:\n\nRua Politeama 48 , EDIF AGENOR CERQUEIRA SALA - CENTRO - Salvador - CEP: 40020-605 - BA\nE-mail\n\n', 'PRESTADOR DE SERVICOS\n\nCPF/CNP J: inscri¢ao Municipal\n\n49.586.312/0001 -18 00,939.334/0014-~40\n\nNome/Razao Social\n\nNORTE SOLUCOES CONTABEIS SOCIEDADE SIMPLES\n\nEnderego:\n\nRua Politeama 48 ,EDIF AGENOR CERQUEIRA SALA- CENTRO - Salvador - CEP: 40020-605 - BA\nE-mail\n\n']

OCR_P2 = 'BASE_CALCULO_RECUPERADA: 0,00\nTOMADOR DE SERVIÇOS ! ADQUIRENTE\n\nNome/Razão Social\n\nRG RESTAURANTE LTDA\n\nCPF/CNPJ inscrição Municipal\n23.918.316/0001-62 ram\n\nEndereço\n\nBVD SHOPPING CAMACARI 0, LOJA 2002 INDUSTRIAL - Camaçari - CEP: 42800-970/BA\n\n\nNúmero da Nota:\n00008799\n\nNúmero da Nota:\n00008799\nData e Hora de Emissão\n\n| 03/11/2026 18:22:50\n\nCódigo de Verificação:\nJGIS-SVSP\n\ndor\n\nPREFEITURA MUNICIPAL DO SALVADOR E\n\nSECRETARIA MUNICIPAL DA FAZENDA Data e Hora de Emissão:\n03/11/2026 18:22:50\n\nNOTA FISÇAL DE SERVIÇOS ELETRÔNICA - Nota Salvador Soma dep orificação:\n\nSérie emitido em 03/11/\nPRESTADOR DE SERVIÇOS\nCPF/CNPJ:\n49.586.312/0001-18\nInscrição Municipal:\n00.939.334/001-40\nNome/Razão Social:\nNORTE SOLUCOES CONTABEIS SOCIEDADE SIMPLES\nEndereço:\nRua Politeama 48 , EDIF AGENOR CERQUEIRA SALA - CENTRO - Salvador - CEP: 40020-605 - BA\n\nNome/Razão Social\n\nRG RESTAURANTE LTDA\n\nCPF/CNPJ Inscrição Munic\n23.918.316/0001-52 ele a\nEndereço\n\nBVD SHOPPING CAMACARI 0, LOJA 2002 INDUSTRIAL - Camaçari - CEP: 42800-970/BA\n\nDISCRIMINAÇÃO DOS SERVIÇOS\nHONORARIOS DE SERVICOS DE CONTABILIDADE\n\nVALOR TOTAL DA NOTA = R$1.621,00\n\nCNAE\n6920601 - Atividades de contabilidade\n\nItem da Lista de Serviços\n01719 - Contabilidade, inclusive serviços técnicos e auxiliares.\nValor Total das Deduções (R$) Base de Cálculo (R$) É um 1%) joga do ISS (R$) [eso Nota Salvador (R$)\n0,00 É hi 0,00\n\nValor INSS (R$) Valor PIS (R$) Valor COFINS (R$) | Valor IR (R$) o) E Sociais [outras Retenções (R$)| Valor Liquido (R$)\n\n0,00 0,00 0,00 0,00 0,00 o 0,00 1.621,00\nAlíquota TBS (%) Valor 85 (R$) Alíquota CÊS (%) | Valor CES (R$)\n\n0,07 143 Ê\n\n083\n\nOUTRAS INFORMAÇÕES\n\n- Esta Nota Salvador foi emitida com respaldo na Lei 7 186/2006\n\n- Esta Nota Salvador substitui o RPS Nº 7859 Série 001, emitido em 03/11/2026\n\n- Nota Salvador emitida por Sociedade de Umprofisstonais\n\n- COMPETÊNCIA: 11/2026 (més/ano)\n\n- Código de Tributação do Município 1719-0/01 - Contabilidade, inclusive sermços técnicos e auxihares\n\n- Os valores de PIS/COFINS referem-se aos Valores de Apuração Própnia, conforme Nota Técnica nº 07 do IBS/CBS\n\n'.rstrip('\n') + '\nSSA_PRESTADOR_RECORTADO\n'

OCR_P3 = 'SP2_COD_VERIF_SEM_HIFEN: 4ITZ5BMD\nSP2DISC_DATILO: 4.05-Licenciamento ou cessão de direito de uso de programas de computação.\nSP2DISC_DATILO: LICENCIAMENTO DO USO DO APLICATIVO TEF NUVEM 03 PDV NADQUIRENTES\nSP2DISC_DATILO: Valor liquido a ser pago: R$ 110,00\nSP2DISC_DATILO: Data de vencimento: 01/12/2026\nSP2DISC_DATILO: Apos o Vencimento, cobrança de multa 2% cobrança de juros 0,3333% ao dia.\nSP2DISC_DATILO: Não retenção de impostos conforme 8 1º do art. 714 do Decreto 9.580 de 22/11/2018 e art. 30 da Lei 10.833 de 29/12/2003.\nSP2DISC_DATILO: CONFORME PREVISTO NO ARTIGO 2ºDALEI12.741 DE 08/12/2012 OVALOR APROXIMADO DE TRIBUTOS: R$ 18,49(16,81%)FONTE: IBPT\nSP2DISC_DATILO: Inclusos nos preços dos bens/serviços acima discriminados: PIS/PASEP-Faturamento, COFINS-Faturamento e ISS-Imposto Sobre Serviços.\nSP2DISC_DATILO: Quaisquer outros tributos incidentes/exigidos sobre esta operação deverão ser acrescidos aos preços acima.\nIRRF (R$) CSLL (R$) COFINS (R$) PIS/PASEP (R$)\n0,00 0,00 0,00 0,00\nCódigo do Serviço\n02800 - Licenciamento ou cessão de direito de uso de programas de computação.\n\nNúmero da Nota\n1088438\nData e Hora de Emissão\n09/11/2026 18:00:00\n\nPREFEITURA DO MUNICIPIO DE SÃO PAULO | ""“\'º “º Not\n1088438\n\nSECRETARIA MUNICIPAL DA FAZENDA osso, - Esso\n09/11/2026 18:00:00\n\nNOTA FISCAL ELETRONICA DE SERVIÇOS - NFS-e\n\nCódigo de Verificação\n\n202611094988631000111 RPS N 1.088.438 Série 1 emitido em 09/11/2026\n: 4ITZ5BMD\n\nSKYTEF PRESTADOR DE SERVIÇOS\nCPF/CNPJ 04.988.631/0001-11 Inscrição Municipal 49675869\n\nNome/Razão Social: SKYTEF SOLUÇÕES EM CAPTURA DE TRANSAÇÕES LTDA\nEndereço: AV DAS NAÇÕES UNIDAS 14171 - VILA GERTRUDES - CEP: 04794-000\nMunicipio:  SAOPAULO UF: SP\n\nTOMADOR DE SERVIÇOS\nNome/Razão Social: RG RESTAURANTE LTDA\n\nC.PF./C.N.P 23.918.316/0001-62 Inscrição Municipal:\nEndereço: BVD SHOPPING CAMACARI, 0 LOJA 2002 - Centro - CEP: 42800-970\nMunicipio: CAMACARI UF: BA E-mail: gilbertossantana@gmail.com\n\nINTERMEDIARIO DE SERVIÇO\nC.P.F./C.N.P - Nome/Razão Social =\n\nDISCRIMINAÇÃO DOS SERVIÇOS\n\n4.05-Licenciamento ou cessão de direito de uso de programas de computação.\nLICENCIAMENTO DO USO DO APLICATIVO TEF NUVEM 03 PDVN ADQUIRENTES\n\nN\n\nValor liquido a ser pago: R$ 110,00\n\nData de vencimento: 01/12/2026\n\nApos o Vencimento, cobrança de multa 2% cobrança de juros 0,3333% ao dia.\n\nNão retenção de impostos conforme $ 1º do art. 714 do Decreto 9.580 de 22/11/2018 e art. 30 da Lei 10.833 de 29/12/2003.\n\nCONFORME PREVISTO NO ARTIGO 2ºDA LEI12.741.DE 08/12/20120 VALOR APROXIMADO DE TRIBUTOS: R$ 18,49(1 6,81%) FONTE: IBPT\n\nInclusos nos preços dos bens/serviços acima discriminados: PIS/PASEP-Faturamento, COFINS-Faturamento e ISS-Imposto Sobre Serviços.\n\nQuaisquer outros tributos incidentes/exigidos sobre esta operação deverão ser acrescidos aos preços acima. > q A) [24 h v Guy) PD)\n\nVALOR TOTAL DOS SERVIÇOS = 110,00\n\nINSS (R$) IRRF (R$) CSLL(R$) COFINS (R$) PISIPASEP (R$)\n0,00 0,00 0,00 0,00 0,00\nCodigo do Servico\n02800 - Licenciamento ou cessão de direito de uso de programas de computação.\nValor Totaldas Deduções (R$) Base de Calculo (R$) Aliquota (%) Valordo ISS (R$) Desconto (R$)\n0,00 110,00 2,90 % 3,19 0,00\nMunicipio da Prestação de Servicos Numero Inscrição da Obra Valor Aproximado dos Tributos /Fonte\n\n3550308 - São Paulo/SP —\nOUTRAS INFORMAÇÕES\n\n(1) Esta NFS-e foi emitida com respaldo na LEIn. 44.097/2005. (2) 3) Esta NFS-e substituio RPSnº 00108843€Série ES , emitida em 09/11/2026\n(3) Data de Vencimento ISS desta NFS-e: 10/12/2026 ; (4)0 ISS relativo a esta NFS-e deverá ser recolhido segundo as regras do DIF por meio do Portal\n\nde Pagamentos em www.prefeitura.sp.gov.br .\n\no:\n\n'


DISCRIMINACAO_P3 = (
    "1.05-Licenciamento ou cessão de direito de uso de programas de computação. "
    "LICENCIAMENTO DO USO DO APLICATIVO TEF NUVEM 03 PDV NADQUIRENTES "
    "Valor liquido a ser pago: R$ 110,00 Data de vencimento: 01/12/2026 "
    "Apos o Vencimento, cobrança de multa 2% cobrança de juros 0,3333% ao dia. "
    "Não retenção de impostos conforme § 1º do art. 714 do Decreto 9.580 de "
    "22/11/2018 e art. 30 da Lei 10.833 de 29/12/2003. CONFORME PREVISTO NO "
    "ARTIGO 2ºDALEI12.741 DE 08/12/2012 OVALOR APROXIMADO DE TRIBUTOS: R$ "
    "18,49(16,81%)FONTE: IBPT Inclusos nos preços dos bens/serviços acima "
    "discriminados: PIS/PASEP-Faturamento, COFINS-Faturamento e ISS-Imposto "
    "Sobre Serviços. Quaisquer outros tributos incidentes/exigidos sobre esta "
    "operação deverão ser acrescidos aos preços acima.")

MANUSCRITO = ("OK", "8850", "0SAF0", "8MJo", "8MWo", "Guy", "[24 h")


def _validar(doc):
    return SPPdfExtractor._validate_cnpj_cpf(SPPdfExtractor.__new__(SPPdfExtractor), doc)


def _parse_ocr(monkeypatch, texto_ocr):
    caminho = "tests/dummy_scan_083635_ocr.pdf"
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


def _xml(xml_texto, encoding):
    root = ET.fromstring(xml_texto.encode(encoding))
    for el in root.iter():
        el.tag = el.tag.split('}')[-1]
    return root


def _campos_nfse(nfse):
    """Todos os textos de campo da nota (para conferir ausência de manuscrito)."""
    partes = [nfse.numero, nfse.codigo_verificacao, nfse.discriminacao]
    for e in (nfse.prestador, nfse.tomador):
        en = e.endereco
        partes += [e.razao_social, e.cnpj_cpf, e.inscricao_municipal, getattr(e, 'email', None),
                   en.logradouro, en.numero, en.complemento, en.bairro]
    return ' | '.join(p for p in partes if p)


# --------------------------------------------------------------- pág. 2


def test_p2_embaralhamento_detectado_so_no_texto_antes_do_recorte():
    assert "49.596.312/0001-18" in OCR_P2_ANTES_DO_RECORTE
    assert ssa_prest.precisa_recorte(OCR_P2_ANTES_DO_RECORTE, _validar)
    assert not ssa_prest.precisa_recorte(OCR_P2, _validar)


def test_p2_campos_votados_do_recorte():
    campos = ssa_prest.campos_votados(LEITURAS_BLOCO_PRESTADOR_P2, _validar)
    assert campos == {
        'cnpj': '49586312000118',
        'im': '00.939.334/001-40',
        'razao': 'NORTE SOLUCOES CONTABEIS SOCIEDADE SIMPLES',
        'endereco': 'Rua Politeama 48 , EDIF AGENOR CERQUEIRA SALA - CENTRO - Salvador - CEP: 40020-605 - BA',
    }


def test_p2_reescrita_do_bloco_reproduz_o_texto_da_pagina():
    campos = ssa_prest.campos_votados(LEITURAS_BLOCO_PRESTADOR_P2, _validar)
    assert ssa_prest.reescrever(OCR_P2_ANTES_DO_RECORTE, OCR_P2_ANTES_DO_RECORTE, campos) == OCR_P2


def test_p2_sem_votos_suficientes_nada_muda():
    campos = ssa_prest.campos_votados(LEITURAS_BLOCO_PRESTADOR_P2[:1], _validar)
    assert ssa_prest.reescrever(OCR_P2_ANTES_DO_RECORTE, OCR_P2_ANTES_DO_RECORTE, campos) \
        == OCR_P2_ANTES_DO_RECORTE


def test_p2_entidades(monkeypatch):
    nfse, layout = _parse_ocr(monkeypatch, OCR_P2)
    assert layout == LAYOUT_SALVADOR
    assert nfse.numero == "00008799"
    assert nfse.codigo_verificacao == "JGIS-SVSP"
    assert nfse.codigo_cnae == "6920601"
    assert nfse.data_emissao.strftime("%d/%m/%Y %H:%M:%S") == "03/11/2026 18:22:50"
    assert nfse.competencia.strftime("%m/%Y") == "11/2026"
    assert nfse.servico_codigo == "1719"
    p, en = nfse.prestador, nfse.prestador.endereco
    assert p.cnpj_cpf == "49586312000118"
    assert p.inscricao_municipal == "0093933400140"
    assert p.razao_social == "NORTE SOLUCOES CONTABEIS SOCIEDADE SIMPLES"
    assert (en.logradouro, en.numero, en.complemento, en.bairro) == (
        "Rua Politeama", "48", "EDIF AGENOR CERQUEIRA SALA", "CENTRO")
    assert (en.codigo_municipio, en.uf, en.cep) == ("2927408", "BA", "40020605")
    t, et = nfse.tomador, nfse.tomador.endereco
    assert t.cnpj_cpf == "23918316000162"
    assert t.razao_social == "RG RESTAURANTE LTDA"
    assert (et.logradouro, et.numero) == ("BVD SHOPPING CAMACARI", "0")
    assert (et.codigo_municipio, et.uf, et.cep) == ("2905701", "BA", "42800970")
    assert nfse.discriminacao == "HONORARIOS DE SERVICOS DE CONTABILIDADE"
    assert not any(m in _campos_nfse(nfse) for m in MANUSCRITO)


def test_p2_valores_sociedade_de_uniprofissionais(monkeypatch):
    nfse, _ = _parse_ocr(monkeypatch, OCR_P2)
    v = nfse.valores
    assert v.valor_servicos == 1621.00
    assert v.base_calculo == 1621.00
    assert (v.aliquota, v.valor_iss, v.valor_deducoes) == (0.0, 0.0, 0.0)
    assert not v.iss_retido
    assert (v.valor_pis, v.valor_cofins, v.valor_inss, v.valor_ir, v.valor_csll) == (0.0,) * 5
    assert v.valor_liquido_nfse == 1621.00
    assert any("Sociedade de Uniprofissionais" in a for a in nfse.avisos)
    assert not any("ilegível" in a for a in nfse.avisos)


def test_p2_xml_abrasf_e_conjunto(monkeypatch):
    nfse, _ = _parse_ocr(monkeypatch, OCR_P2)
    root = _xml(Abrasf201Transformer().transform(nfse), 'utf-8')
    campos = {c.tag: c.text for c in next(root.iter('Valores'))}
    assert campos['ValorServicos'] == "1621.00"
    assert campos['IssRetido'] == "2"
    assert campos.get('ValorIss', "0.00") == "0.00"
    assert next(root.iter('Cnpj')).text in ("49586312000118", "23918316000162")
    assert "49586312000118" in [c.text for c in root.iter('Cnpj')]
    assert next(root.iter('CodigoCnae')).text == "6920601"
    assert next(root.iter('CodigoVerificacao')).text == "JGIS-SVSP"
    root = _xml(ConjuntoDadosTransformer().transform(nfse), 'iso-8859-1')
    assert next(root.iter('CodigoCnae')).text == "6920601"
    assert next(root.iter('CodigoVerificacao')).text == "JGIS-SVSP"
    campos = {c.tag: c.text for c in next(root.iter('Valores'))}
    assert campos['ValorServicos'] == "1621,00"
    assert campos['ValorLiquidoNfse'] == "1621,00"


def test_p2_cnae_ilegivel_vira_sentinela_com_aviso(monkeypatch):
    texto = OCR_P2.replace("6920601 - Atividades", "69Z06O1 - Atividades")
    nfse, _ = _parse_ocr(monkeypatch, texto)
    assert nfse.codigo_cnae is None
    assert any("CNAE impresso ilegível" in a for a in nfse.avisos)
    root = _xml(Abrasf201Transformer().transform(nfse), 'utf-8')
    assert next(root.iter('CodigoCnae')).text == "0000000"


def test_salvador_sem_o_recorte_mantem_a_convencao(monkeypatch):
    # Sem a marca do recorte do prestador: código sem hífen e sem CNAE,
    # como em todo o Salvador escaneado.
    texto = OCR_P2.replace(ssa_prest.MARCA_RECORTE, "", 1)
    nfse, _ = _parse_ocr(monkeypatch, texto)
    assert nfse.codigo_verificacao == "JGISSVSP"
    assert nfse.codigo_cnae is None
    assert not any("CNAE" in a for a in nfse.avisos)


# --------------------------------------------------------------- pág. 3


def test_p3_roteada_para_sao_paulo_escaneada(monkeypatch):
    _nfse, layout = _parse_ocr(monkeypatch, OCR_P3)
    assert layout == LAYOUT_SAO_PAULO_2


def test_fatura_skytef_digital_segue_no_layout_skytef():
    ext = SPPdfExtractor.__new__(SPPdfExtractor)
    ext.from_ocr = False
    assert ext._detect_layout_page(OCR_P3) == LAYOUT_SP_SKYTEF
    ext.from_ocr = True
    assert ext._detect_layout_page("SKYTEF 04.988.631/0001-11 Qive fatura") == LAYOUT_SP_SKYTEF


def test_p3_cabecalho(monkeypatch):
    nfse, _ = _parse_ocr(monkeypatch, OCR_P3)
    assert nfse.numero == "1088438"
    assert nfse.codigo_verificacao == "4ITZ5BMD"
    assert nfse.data_emissao.strftime("%d/%m/%Y %H:%M:%S") == "09/11/2026 18:00:00"
    assert nfse.competencia.strftime("%m/%Y") == "11/2026"
    assert nfse.servico_codigo == "02800"


def test_p3_entidades(monkeypatch):
    nfse, _ = _parse_ocr(monkeypatch, OCR_P3)
    p, en = nfse.prestador, nfse.prestador.endereco
    assert p.cnpj_cpf == "04988631000111"
    assert p.inscricao_municipal == "49675869"
    assert p.razao_social == "SKYTEF SOLUÇÕES EM CAPTURA DE TRANSAÇÕES LTDA"
    assert (en.logradouro, en.numero, en.bairro) == ("AV DAS NAÇÕES UNIDAS", "14171", "VILA GERTRUDES")
    assert (en.codigo_municipio, en.uf, en.cep) == ("3550308", "SP", "04794000")
    assert not getattr(p, 'email', None)
    t, et = nfse.tomador, nfse.tomador.endereco
    assert t.cnpj_cpf == "23918316000162"
    assert t.razao_social == "RG RESTAURANTE LTDA"
    assert (et.logradouro, et.numero, et.complemento, et.bairro) == (
        "BVD SHOPPING CAMACARI", "0", "LOJA 2002", "Centro")
    assert (et.codigo_municipio, et.uf, et.cep) == ("2905701", "BA", "42800970")
    assert t.email == "gilbertossantana@gmail.com"


def test_p3_valores(monkeypatch):
    nfse, _ = _parse_ocr(monkeypatch, OCR_P3)
    v = nfse.valores
    assert (v.valor_servicos, v.valor_deducoes, v.base_calculo) == (110.0, 0.0, 110.0)
    assert round(v.aliquota, 4) == 0.029
    assert v.valor_iss == 3.19
    assert not v.iss_retido
    assert (v.valor_pis, v.valor_cofins, v.valor_inss, v.valor_ir, v.valor_csll) == (0.0,) * 5
    assert v.valor_liquido_nfse == 110.0
    assert not any("zero" in a for a in nfse.avisos)


def test_p3_discriminacao_sem_manuscrito(monkeypatch):
    nfse, _ = _parse_ocr(monkeypatch, OCR_P3)
    assert "Guy)" in OCR_P3  # a anotação está na leitura de página inteira
    assert nfse.discriminacao == DISCRIMINACAO_P3
    assert not any(m in _campos_nfse(nfse) for m in MANUSCRITO)


def test_p3_xml_abrasf(monkeypatch):
    nfse, _ = _parse_ocr(monkeypatch, OCR_P3)
    root = _xml(Abrasf201Transformer().transform(nfse), 'utf-8')
    campos = {c.tag: c.text for c in next(root.iter('Valores'))}
    assert campos['ValorServicos'] == "110.00"
    assert campos['BaseCalculo'] == "110.00"
    assert campos['ValorIss'] == "3.19"
    assert campos['IssRetido'] == "2"
    assert next(root.iter('ItemListaServico')).text == "02800"
    assert next(root.iter('CodigoVerificacao')).text == "4ITZ5BMD"
    assert next(root.iter('Discriminacao')).text == DISCRIMINACAO_P3


def test_p3_xml_conjunto(monkeypatch):
    nfse, _ = _parse_ocr(monkeypatch, OCR_P3)
    root = _xml(ConjuntoDadosTransformer().transform(nfse), 'iso-8859-1')
    campos = {c.tag: c.text for c in next(root.iter('Valores'))}
    assert campos['ValorServicos'] == "110,00"
    assert campos['ValorIss'] == "3,19"
    assert campos['ValorLiquidoNfse'] == "110,00"
    assert next(root.iter('ItemListaServico')).text == "2800"


# ------------------------------------------------ funções puras (SKYTEF)


def test_descolar_so_casos_inequivocos():
    assert skytef.descolar("AVDAS NAÇÕES UNIDAS") == "AV DAS NAÇÕES UNIDAS"
    assert skytef.descolar("RG RESTAURANTELTDA") == "RG RESTAURANTE LTDA"
    assert skytef.descolar("AVENIDA PAULISTA") == "AVENIDA PAULISTA"
    assert skytef.descolar("AVDA BRASIL") == "AVDA BRASIL"


def test_montar_endereco_com_colunas():
    assert skytef.montar_endereco(["AV DAS NAÇÕES UNIDAS", "14171", "VILA GERTRUDES"], "04794-000") == \
        "Endereço: AV DAS NAÇÕES UNIDAS 14171 - VILA GERTRUDES - CEP: 04794-000"
    assert skytef.montar_endereco(["SO UMA COLUNA"], "04794-000") is None


def test_corrigir_discriminacao_so_com_o_texto_do_item_105():
    assert skytef.corrigir_discriminacao(
        "4.05-Licenciamento ou cessão de direito de uso de programas de computação. X") == \
        "1.05-Licenciamento ou cessão de direito de uso de programas de computação. X"
    assert skytef.corrigir_discriminacao("4.05-Acupuntura") == "4.05-Acupuntura"
    assert skytef.corrigir_discriminacao("conforme 8 1º do art. 714") == "conforme § 1º do art. 714"
    assert skytef.corrigir_discriminacao("valor 8 1º lote") == "valor 8 1º lote"


def test_codigo_sem_hifen_exige_letra_e_digito():
    assert skytef.codigo_sem_hifen_valido("4ITZ5BMD")
    assert not skytef.codigo_sem_hifen_valido("49675869")
    assert not skytef.codigo_sem_hifen_valido("ABCDEFGH")
    assert not skytef.codigo_sem_hifen_valido("4ITZ-5BMD")


def test_votar_exige_dois_votos_e_vantagem():
    assert skytef.votar(["A", "A", "B"]) == "A"
    assert skytef.votar(["A", "B"]) is None
    assert skytef.votar(["A", "A", "B", "B"]) is None


def test_aplicar_trocas_so_nas_linhas_casadas():
    texto = "x\nEndereço:  AVDAS  14171 CEP: 1\ny"
    assert skytef.aplicar_trocas(texto, {"Endereço: AVDAS 14171 CEP: 1": "NOVA"}) == "x\nNOVA\ny"
    assert skytef.aplicar_trocas(texto, {}) == texto


def test_linhas_datilografadas_perfil_padrao_inalterado():
    # Courier: linha recuada 3,6 caracteres e cauda tabulada de confiança
    # alta ficam FORA no perfil padrão; dentro no perfil proporcional.
    data = {'text': ['Linha', 'um', 'Recuada', 'pago:', 'R$', '110,00', 'acima.', 'rabisco'],
            'block_num': [1] * 8, 'par_num': [1] * 8,
            'line_num': [1, 1, 2, 3, 3, 3, 4, 4],
            'left': [0, 60, 36, 0, 100, 160, 0, 400], 'top': [0, 0, 20, 40, 40, 40, 60, 60],
            'width': [50, 20, 70, 50, 20, 60, 60, 70], 'conf': [96, 96, 96, 96, 90, 96, 96, 20]}
    padrao, _ = sp_dat.linhas_datilografadas(data, 1.0, 1000, 10.0)
    assert [t for _y, t in padrao] == [['Linha', 'um'], ['pago:'], ['acima.']]
    prop, _ = sp_dat.linhas_datilografadas(data, 1.0, 1000, 10.0, **sp_dat.PERFIL_PROPORCIONAL)
    assert [t for _y, t in prop] == [['Linha', 'um'], ['Recuada'], ['pago:', 'R$', '110,00'], ['acima.']]
