# -*- coding: utf-8 -*-
"""NFS-e CPqD de Camaçari/BA emitida pela F&F (CNPJ 13.398.812/0001-89).

Achado real 2026-12-23: pág. 46 de "Notas_Fiscais_Recebidas_11.2026_-_
Guarajuba_Suites.pdf", NFS-e nº 5571 (emissão 27/11/2026 10:18), F & F
COMERCIO E SERV DE TELECOMUNICACAO E SEG ELETRONICA LTDA - ME -> PH GESTAO E
CONSULTORIA S A, locação de CFTV, R$ 1.241,60, ISS a recolher pelo prestador.

A detecção pelo CNPJ da F&F (LAYOUT_FF_LOCACAO, fatura de locação) vem antes
da marca de Camaçari; os extratores da fatura (bloco "DESTINATARIO", "VALOR
TOTAL DA FATURA") não acham nada na grade CPqD e a nota saía com o tomador
sentinela, os valores zerados e o código de verificação "FATURA". Correção
de escopo estrito: só TOMADOR, VALORES e CÓDIGO DE VERIFICAÇÃO (ampliação
autorizada pelo usuário) passam a ser lidos pelos extratores do Camaçari
escaneado.

OCR_PAG46: texto REAL que `_extract_via_ocr` entrega ao extrator para a
página 46 isolada (página inteira + recortes do cabeçalho), verbatim.
"""
import os

import pytest

from src.extractors.pdf_extractor import SPPdfExtractor, LAYOUT_FF_LOCACAO

OCR_PAG46 = """Número da Nota
5571
Data de Emissão
27/11/2026 10:18
Código de autenticidade
RAGYC2NUH
CA LTDA - ME
)024621001
Nº: S/N
TE GORDO)

mero da Nota
5571
ata de Emissão
27/11/2026 10:18
ódigo de autenticidade
RAGYC2NUH

- ME
1

Nº: S/N
0)

UF: BA

ii ir a Número da Nota
= PREFEITURA MUNICIPAL DE CAMAÇARI
AE Ra a Data de Emissão
e, NOTA FISCAL DE SERVIÇOS ELETRÔNICA
RAGYC2NUH
PRESTADOR DE SERVIÇOS
Nome/Razão Social: F & F COMERCIO E SERV DE TELECOMUNICACAO E SEG ELETRONICA LTDA - ME
CPF/CNPJ: 13.398.812/0001-89 Inscrição Municipal: 0024621001
Logradouro: | RUA SENHOR DO BONFIM Nº: SIN
Compl.: LOJA O3 Bairro: MONTE GORDO (MONTE GORDO)
CEP: 42839852 Município: CAMAÇARI UF: BA
TOMADOR DE SERVIÇOS
Nome/Razão Social: PH GESTAO E CONSULTORIA S A
CPF/CNPJ: 25.311.856/0001-09 Inscrição Municipal: 0032346001
Logradouro: | ALAMEDA HUMAITA Nº: S/N
Compl.: COND GUARAJUBA S PREMIUS Bairro: GUARAJUBA (MONTE GORDO)
CEP: 42840562 Município: CAMAÇARI UF: BA
DISCRIMINAÇÃO DOS SERVIÇOS
DESCRIÇÃO QTD VALOR UNIT (R$) VALOR TOTAL (R$)
CONTRATO DE LOCAÇÃO DE CFTV - GUARAJUBA SAUITES 1,0000 1.241,60 1.241,60
EEE ML PDF (Ea Es
Retenções (R$) Totais (R$)
PIS: 0,00 | Valor dos Serviços (R$) 1.241,60
COFINS: 0,00 | Deduções (-) 0,00
INSS: 0,00 | Base de Cálculo (=) 1.241,60
IR: 0,00 | Alíquota (%) 0,00
CSLL: 0,00 | Valor do ISS (R$) 0,00
Outras: 0,00 | Valor Líquido da Nota (=) 1.241,60
Total de Retenções: 0,00
Tipo de tributação: A RECOLHER PELO PRESTADOR Data da prestação do serviço: 27/11/2026
Município da prestação do serviço: 2905701 - CAMACARI
Município da tributação: 2905701 - CAMACARI
CNAE: 7739-0/99 - ALUGUEL DE OUTRAS MÁQUINAS E EQUIPAMENTOS COMERCIAIS E INDUSTRIAIS NÃO ESPECIFICADOS
ANTERIORMENTE, SEM OPERADOR
Serviço: 009901 - LOCAÇÃO DE BENS MÓVEIS
CPqD - Gestão Pública Data Impressão: 27/11/2026 10:19
"""


def _parse(monkeypatch, texto):
    dummy_path = "tests/dummy_ff_cpqd_camacari_5571.pdf"
    with open(dummy_path, "wb") as f:
        f.write(b"%PDF-1.4")
    monkeypatch.setattr("src.extractors.pdf_extractor.extract_text", lambda path: "")
    monkeypatch.setattr(SPPdfExtractor, "_extract_via_ocr", lambda self: texto)
    try:
        ext = SPPdfExtractor(dummy_path)
        notas = ext.parse_multiple()
    finally:
        os.remove(dummy_path)
    assert len(notas) == 1
    return notas[0]


def test_tomador_do_bloco_tomador_de_servicos(monkeypatch):
    t = _parse(monkeypatch, OCR_PAG46).tomador
    assert t.cnpj_cpf == "25311856000109"
    assert t.razao_social == "PH GESTAO E CONSULTORIA S A"
    assert t.inscricao_municipal == "0032346001"
    assert t.endereco.logradouro == "ALAMEDA HUMAITA"
    assert t.endereco.numero == "S/N"
    assert t.endereco.complemento == "COND GUARAJUBA S PREMIUS"
    assert t.endereco.bairro == "GUARAJUBA (MONTE GORDO)"
    assert t.endereco.cep == "42840562"
    assert t.endereco.codigo_municipio == "2905701"
    assert t.endereco.uf == "BA"


def test_grade_de_valores_cpqd(monkeypatch):
    nfse = _parse(monkeypatch, OCR_PAG46)
    v = nfse.valores
    assert v.valor_servicos == pytest.approx(1241.60)
    assert v.valor_deducoes == pytest.approx(0.0)
    assert v.base_calculo == pytest.approx(1241.60)
    assert v.aliquota == pytest.approx(0.0)
    assert v.valor_iss == pytest.approx(0.0)
    assert v.valor_liquido_nfse == pytest.approx(1241.60)
    assert v.iss_retido is False
    for ret in (v.valor_pis, v.valor_cofins, v.valor_inss, v.valor_ir,
                v.valor_csll, v.outras_retencoes):
        assert ret == pytest.approx(0.0)
    assert "Dados do tomador não identificados" not in nfse.avisos
    assert "Valor dos serviços extraído como zero" not in nfse.avisos


def test_codigo_de_autenticidade_impresso(monkeypatch):
    # Ampliação autorizada pelo usuário: o "Código de autenticidade" impresso
    # (RAGYC2NUH), não a convenção "FATURA" das faturas de locação.
    nfse = _parse(monkeypatch, OCR_PAG46)
    assert nfse.codigo_verificacao == "RAGYC2NUH"
    assert "Código de verificação/autenticidade não encontrado" not in nfse.avisos


def test_codigo_ilegivel_vira_sentinela_com_aviso(monkeypatch):
    nfse = _parse(monkeypatch, OCR_PAG46.replace("RAGYC2NUH", "~~"))
    assert nfse.codigo_verificacao == "XXXX-XXXX"
    assert "Código de verificação/autenticidade não encontrado" in nfse.avisos


def test_escopo_estrito_demais_campos_inalterados(monkeypatch):
    # Só tomador, valores e código de verificação mudam: os demais campos
    # seguem o LAYOUT_FF_LOCACAO (fora do escopo desta correção).
    nfse = _parse(monkeypatch, OCR_PAG46)
    assert nfse.numero == "5571"
    assert nfse.prestador.cnpj_cpf == "13398812000189"
    assert nfse.servico_codigo == "0601"


def test_gate_exige_as_tres_ancoras_da_grade_cpqd():
    ext = SPPdfExtractor.__new__(SPPdfExtractor)
    ext.layout = LAYOUT_FF_LOCACAO
    ext.raw_text = OCR_PAG46.replace("\n", "\r\n")
    assert ext._ff_locacao_nfse_cpqd_camacari()
    for ancora in ("CPqD - Gestão Pública", "TOMADOR DE SERVIÇOS",
                   "Valor dos Serviços (R$)"):
        ext.raw_text = OCR_PAG46.replace(ancora, "")
        assert not ext._ff_locacao_nfse_cpqd_camacari(), ancora
    ext.raw_text = OCR_PAG46
    ext.layout = "camacari_ba_scan_v3"
    assert not ext._ff_locacao_nfse_cpqd_camacari()
