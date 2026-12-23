# -*- coding: utf-8 -*-
"""NFS-e CPqD de Camaçari/BA emitida pela F&F (CNPJ 13.398.812/0001-89).

Achado real 2026-12-23: pág. 46 de "Notas_Fiscais_Recebidas_11.2026_-_
Guarajuba_Suites.pdf", NFS-e nº 5571 (emissão 27/11/2026 10:18), F & F
COMERCIO E SERV DE TELECOMUNICACAO E SEG ELETRONICA LTDA - ME -> PH GESTAO E
CONSULTORIA S A, locação de CFTV, R$ 1.241,60, ISS a recolher pelo prestador.

O CNPJ da F&F roteava a página para LAYOUT_FF_LOCACAO (fatura de locação de
CFTV, prestador fixo), antes da marca de Camaçari: tomador sentinela, valores
zerados, código "FATURA", prestador/endereço/telefone do cadastro fixo, hora
da emissão perdida, discriminação com a página inteira, item 0601 e CNAE
zerado. Agora a página segue para o Camaçari escaneado (LAYOUT_CAMACARI_3),
com ajustes restritos a esta nota (Nº "SIN"/"LOJA O3" do OCR, CNAE, item
9901 -> "0000" + aviso, competência da data da prestação, tipo de
tributação lido).

OCR_PAG46: texto REAL que `_extract_via_ocr` entrega ao extrator para a
página 46 isolada (página inteira + recortes do cabeçalho), verbatim.
"""
import os
from datetime import datetime

import pytest

from src.extractors.pdf_extractor import (
    SPPdfExtractor, LAYOUT_CAMACARI_3, LAYOUT_FF_LOCACAO)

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

AVISO_ITEM = (
    "Código de tributação municipal impresso (009901 - LOCAÇÃO DE BENS MÓVEIS) "
    "não é item da LC 116/2003 - ItemListaServico/CodigoTributacaoMunicipio "
    "mantidos como \"0000\" (mesma convenção do 9901 de Camaçari/SISLOC); "
    "classificar o serviço manualmente")


def _parse(monkeypatch, texto, layout_out=None):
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


def test_cabecalho_numero_codigo_emissao_competencia(monkeypatch):
    nfse = _parse(monkeypatch, OCR_PAG46)
    assert nfse.numero == "5571"
    assert nfse.codigo_verificacao == "RAGYC2NUH"
    # "Data de Emissão 27/11/2026 10:18" do cabeçalho, não a "Data
    # Impressão: 27/11/2026 10:19" do rodapé.
    assert nfse.data_emissao == datetime(2026, 11, 27, 10, 18)
    # Mês da "Data da prestação do serviço: 27/11/2026", dia 01.
    assert nfse.competencia == datetime(2026, 11, 1)


def test_prestador_impresso_sem_cadastro_fixo(monkeypatch):
    p = _parse(monkeypatch, OCR_PAG46).prestador
    assert p.cnpj_cpf == "13398812000189"
    assert p.razao_social == "F & F COMERCIO E SERV DE TELECOMUNICACAO E SEG ELETRONICA LTDA - ME"
    assert p.inscricao_municipal == "0024621001"
    e = p.endereco
    assert e.logradouro == "RUA SENHOR DO BONFIM"
    assert e.numero == "S/N"          # OCR leu "SIN"
    assert e.complemento == "LOJA 03"  # OCR leu "LOJA O3"
    assert e.bairro == "MONTE GORDO (MONTE GORDO)"
    assert e.cep == "42839852"
    assert e.codigo_municipio == "2905701"
    assert e.uf == "BA"
    assert p.telefone is None  # nenhum telefone impresso no bloco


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
    assert t.telefone is None  # nenhum telefone impresso no bloco


def test_grade_de_valores_e_tipo_de_tributacao(monkeypatch):
    nfse = _parse(monkeypatch, OCR_PAG46)
    v = nfse.valores
    assert v.valor_servicos == pytest.approx(1241.60)
    assert v.valor_deducoes == pytest.approx(0.0)
    assert v.base_calculo == pytest.approx(1241.60)
    assert v.aliquota == pytest.approx(0.0)
    assert v.valor_iss == pytest.approx(0.0)
    assert v.valor_liquido_nfse == pytest.approx(1241.60)
    # "Tipo de tributação: A RECOLHER PELO PRESTADOR" -> não retido.
    assert v.iss_retido is False
    assert v.valor_iss_retido == pytest.approx(0.0)
    for ret in (v.valor_pis, v.valor_cofins, v.valor_inss, v.valor_ir,
                v.valor_csll, v.outras_retencoes):
        assert ret == pytest.approx(0.0)
    assert "Dados do tomador não identificados" not in nfse.avisos
    assert "Valor dos serviços extraído como zero" not in nfse.avisos
    assert not any("Tipo de tributação" in a for a in nfse.avisos)


def test_discriminacao_cnae_e_item(monkeypatch):
    nfse = _parse(monkeypatch, OCR_PAG46)
    assert nfse.discriminacao == "CONTRATO DE LOCAÇÃO DE CFTV - GUARAJUBA SAUITES"
    assert nfse.codigo_cnae == "7739099"
    # "Serviço: 009901 - LOCAÇÃO DE BENS MÓVEIS": 9901 não é item da LC 116
    # -> "0000" + aviso (convenção do 9901 do Camaçari SISLOC/ERP).
    assert nfse.servico_codigo == "0000"
    assert AVISO_ITEM in nfse.avisos


def test_codigo_ilegivel_vira_sentinela_com_aviso(monkeypatch):
    nfse = _parse(monkeypatch, OCR_PAG46.replace("RAGYC2NUH", "~~"))
    assert nfse.codigo_verificacao == "XXXX-XXXX"
    assert "Código de verificação/autenticidade não encontrado" in nfse.avisos


def test_tipo_de_tributacao_ilegivel_gera_aviso(monkeypatch):
    nfse = _parse(monkeypatch, OCR_PAG46.replace("A RECOLHER PELO PRESTADOR", "~~"))
    assert nfse.valores.iss_retido is False
    assert ("Tipo de tributação não lido na nota - IssRetido mantido como não "
            "retido; confira") in nfse.avisos


def test_gate_exige_cnpj_ff_e_as_tres_ancoras_da_grade_cpqd():
    ext = SPPdfExtractor.__new__(SPPdfExtractor)
    assert ext._nfse_cpqd_camacari_ff(OCR_PAG46)
    assert ext._nfse_cpqd_camacari_ff(OCR_PAG46.replace("\n", "\r\n"))
    for trecho in ("13.398.812/0001-89", "CPqD - Gestão Pública",
                   "TOMADOR DE SERVIÇOS", "Valor dos Serviços (R$)"):
        assert not ext._nfse_cpqd_camacari_ff(OCR_PAG46.replace(trecho, "")), trecho


def test_rota_camacari_e_fatura_ff_continua_ff(monkeypatch):
    ext = SPPdfExtractor.__new__(SPPdfExtractor)
    monkeypatch.setattr(SPPdfExtractor, "_pagina_e_escaneada", lambda self: True)
    assert ext._detect_layout_page(OCR_PAG46) == LAYOUT_CAMACARI_3
    # Sem a grade CPqD (fatura de locação da F&F) a rota pelo CNPJ não muda.
    fatura = OCR_PAG46.replace("CPqD - Gestão Pública", "").replace(
        "PREFEITURA MUNICIPAL DE CAMAÇARI", "")
    assert ext._detect_layout_page(fatura) == LAYOUT_FF_LOCACAO
