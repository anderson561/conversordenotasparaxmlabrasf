# -*- coding: utf-8 -*-
"""ISBET (Nota de Contribuição Solidária) - Número = "Boleto Nº" quando o OCR
de página inteira não lê a célula.

Achado real, nota SAL-2026-02430 (BONI TRANSPORTES, 20/11/2026, R$ 130,00):
o scan imprime "Boleto Nº:680969" nítido, mas o OCR de página inteira leu
"Boleto NE-GBOdCO". Sem match do rótulo, o Número caía no fallback genérico e
pegava o "1111" do ENDEREÇO do prestador (Av. Embaixador Abelardo Bueno 1111).
Correção: recorte dedicado da linha do "Boleto" (`_ocr_recut_isbet_boleto`,
dois zooms que precisam concordar); se o recorte também falhar, sentinela
"00000000" + aviso - nunca o número do endereço.
"""
import os

import pymupdf
import pytest

from src.extractors.pdf_extractor import SPPdfExtractor

FIXTURES = os.path.join(os.path.dirname(__file__), "fixtures")

# Texto REAL do OCR de página inteira (Tesseract, via _extract_via_ocr) da nota
# "ISBET - 2430.pdf", verbatim - inclusive o "Boleto NE-GBOdCO" ilegível.
MOCK_TEXT_02430 = 'Instituto Brasileiro Pró Educação, Trabalho e NOTA DE CONTRIBUIÇÃO SOLIDÁRIA\nDesenvolvimento\n\nAv. Embaixador Abelardo Bueno 1111 Bloco 02, Nº:SAL-2026-02430\nloja 109 - Rio de Janeiro - Tel: (21) 2122153066\n\nNatureza dos Jovem Aprendiz\nserviços:\nCNPJ 43.126.366/0001-14 Data de Emissão: 20/11/2026 10:48:14\n\nCNAS R0268/2003 / CEBAS Portaria nº 248, 20.09.18 - D.O.U. 28.09.2018. | Boleto NE-GBOdCO\nRegistro Civil Pessoas Jurídicas 86705 LA nº 27 o 6\n\nUSUÁRIO DOS SERVIÇOS\n\nNome: BONI TRANSPORTES LOGISTICA E COMERCIO LTDA,\n\nEnd.: Rua Maria Quiteria 263 Galpão Desmembramento Diamante\n\nCEP: 42738205 Bairro: Itinga Município:Lauro de Freitas UF: BA\n\nCNPJ: 04555283000350 IE: 159096901 NO | IM: 10035914 Cond. Pagto: No vencimento contratado\n\n| Quant. | Discriminação dos serviços Unitário R$\nEEN Referente-a receita institucional do mês 11/2026 130,00\n\nValor total da\nNota: R$\n\nAtestamos que os serviços constantes nesta Nota de Contribuição Solidária foram executados.\nOs valores desta nota referente a receita institucional, são dedutíveis do IR, conforme art. 13, da Lei 9.249/95,\ncombinado com a Instrução Normativa da Secretaria da Receita Federal 11/1996.\n\nTotal R$\n130,00\n\n130,00\n\nNo:SAL-2026-02430\n\nRelação de Jovens Aprendizes\n\nNome Fantasia CNPJ Início Fim Ref. VLSalário VLRI Total\nContrato Contrato\n\nREBEKA SENA DA SILVA BONI TRANSPORTES 045552830003 17/07/2025 15/07/2027 11/2026 759,00 130,00 130,00\n\nJUNQUEIRA LOGISTICA E 50\n\nCOMERCIO LTDA\n\n'


def _parse(monkeypatch, recut_boleto, dummy_path):
    with open(dummy_path, "wb") as f:
        f.write(b"%PDF-1.4")
    monkeypatch.setattr("src.extractors.pdf_extractor.extract_text", lambda path: "")
    monkeypatch.setattr(SPPdfExtractor, "_extract_via_ocr", lambda self: MOCK_TEXT_02430)
    monkeypatch.setattr(SPPdfExtractor, "_ocr_recut_instituto_valor", lambda self: "")
    monkeypatch.setattr(SPPdfExtractor, "_ocr_recut_isbet_boleto", recut_boleto)
    try:
        nfse_list = SPPdfExtractor(dummy_path).parse_multiple()
    finally:
        if os.path.exists(dummy_path):
            os.remove(dummy_path)
    assert len(nfse_list) == 1
    return nfse_list[0]


def test_isbet_2430_numero_vem_do_recorte_do_boleto(monkeypatch):
    nfse = _parse(monkeypatch, lambda self: "680969", "tests/dummy_isbet_2430.pdf")
    assert nfse.numero == "680969"
    assert not any("Número da nota" in a for a in nfse.avisos)


def test_isbet_2430_recorte_falhou_vira_sentinela_nunca_numero_do_endereco(monkeypatch):
    nfse = _parse(monkeypatch, lambda self: "", "tests/dummy_isbet_2430_sent.pdf")
    assert nfse.numero == "00000000"
    assert nfse.numero != "1111"
    assert any("Número da nota não encontrado" in a for a in nfse.avisos)


def test_isbet_boleto_legivel_na_pagina_inteira_nao_usa_recorte(monkeypatch):
    texto = MOCK_TEXT_02430.replace("Boleto NE-GBOdCO", "Boleto Nº:680969")

    def _nao_chamar(self):
        raise AssertionError("recorte não deveria rodar")

    monkeypatch.setattr("src.extractors.pdf_extractor.extract_text", lambda path: "")
    monkeypatch.setattr(SPPdfExtractor, "_extract_via_ocr", lambda self: texto)
    monkeypatch.setattr(SPPdfExtractor, "_ocr_recut_instituto_valor", lambda self: "")
    monkeypatch.setattr(SPPdfExtractor, "_ocr_recut_isbet_boleto", _nao_chamar)
    dummy = "tests/dummy_isbet_2430_leg.pdf"
    with open(dummy, "wb") as f:
        f.write(b"%PDF-1.4")
    try:
        nfse = SPPdfExtractor(dummy).parse_multiple()[0]
    finally:
        os.remove(dummy)
    assert nfse.numero == "680969"


def _pdf_da_fixture(tmp_path):
    """PDF de 1 página contendo só o recorte real (zoom 3) da região
    "Data de Emissão / Boleto Nº:680969" da nota 2430."""
    png = os.path.join(FIXTURES, "isbet_2430_boleto_3x.png")
    from PIL import Image
    w, h = Image.open(png).size
    doc = pymupdf.open()
    pg = doc.new_page(width=w / 3, height=h / 3)
    pg.insert_image(pg.rect, filename=png)
    caminho = str(tmp_path / "isbet_2430_boleto.pdf")
    doc.save(caminho)
    doc.close()
    return caminho


def test_recorte_boleto_le_680969_no_scan_real(tmp_path):
    pytesseract = pytest.importorskip("pytesseract")
    try:
        pytesseract.get_tesseract_version()
    except Exception:  # noqa: BLE001
        pytest.skip("Tesseract indisponível")
    ext = SPPdfExtractor.__new__(SPPdfExtractor)
    ext.pdf_path = _pdf_da_fixture(tmp_path)
    assert ext._ocr_recut_isbet_boleto() == "680969"


def test_recorte_boleto_leituras_divergentes_devolve_vazio(tmp_path, monkeypatch):
    import pytesseract
    monkeypatch.setattr(pytesseract, "image_to_data", lambda *a, **k: {
        "text": ["Data", "Boleto"], "left": [10, 10], "top": [5, 40], "height": [20, 20]})
    leituras = iter(["Boleto Nº:680969", "Boleto Nº:680989"])
    monkeypatch.setattr(pytesseract, "image_to_string", lambda *a, **k: next(leituras))
    ext = SPPdfExtractor.__new__(SPPdfExtractor)
    ext.pdf_path = _pdf_da_fixture(tmp_path)
    assert ext._ocr_recut_isbet_boleto() == ""


def test_recorte_boleto_sem_ancora_devolve_vazio(tmp_path, monkeypatch):
    import pytesseract
    monkeypatch.setattr(pytesseract, "image_to_data", lambda *a, **k: {
        "text": ["Data"], "left": [10], "top": [5], "height": [20]})
    ext = SPPdfExtractor.__new__(SPPdfExtractor)
    ext.pdf_path = _pdf_da_fixture(tmp_path)
    assert ext._ocr_recut_isbet_boleto() == ""


def test_recorte_boleto_sem_pdf_real_devolve_vazio(tmp_path):
    caminho = tmp_path / "x.pdf"
    caminho.write_bytes(b"%PDF-1.4")
    ext = SPPdfExtractor.__new__(SPPdfExtractor)
    ext.pdf_path = str(caminho)
    assert ext._ocr_recut_isbet_boleto() == ""
