# -*- coding: utf-8 -*-
"""Nota Salvador/BA nº 00069657 escaneada (PDF só imagem), SERVDONTO - PLANO
DE ASSISTENCIA ODONTOLOGICA LTDA -> SOHO RESTAURANTE LTDA., R$ 1.529,00.

Achado real 2026-12-04: a marca d'água diagonal "O ISS DEVE SER RETIDO"
destrói os DOIS rótulos de entidade ("PRESDAD RVIÇOS", "TOMADOR DE SERV s
UIREN"), a célula "Valor do ISS", metade da 2ª linha da grade e o centro da
discriminação. Saía: prestador sentinela "00000000000100"/"JOR 00069657",
tomador com a IM do prestador, valor 529,00, Alíquota/ISS 0, IssRetido 2,
código "MMVBDOQC" e discriminação com lixo de OCR.

`MOCK_TEXT` é o texto REAL de `_extract_via_ocr` na branch (página inteira +
os recortes de `_ocr_page`: blocos de entidade por maioria, valor total,
código por maioria e os marcadores SSA_*). As últimas linhas do texto, a
partir de "Número da Nota:" logo após "BASE_CALCULO_RECUPERADA", são a
leitura de página inteira — idêntica à do main.
"""
import os

import pytest

from src.extractors.pdf_extractor import SPPdfExtractor
from src.extractors import salvador_marca_agua as ssa_ma

MOCK_TEXT = "VALOR TOTAL DA NOTA = R$ 1.529,00\nCódigo de Verificação: MMVB-D6QC\nPRESTADOR DE SERVIÇOS\nCPF/CNPJ:\n05.774.975/0002-71\nInscrição Municipal:\n00.378.062/001-37\nNome/Razão Social:\nSERVDONTO - PLANO DE ASSISTENCIA ODONTOLOGICA LTDA\nEndereço:\nAve Tancredo Neves 002227 - CAMINHO DAS ARVORES - Salvador - CEP: 41820-021 - BA\nTOMADOR DE SERVIÇOS\nCPF/CNPJ:\n02.077.434/0001-15\nInscrição Municipal:\n00.142.642/001-23\nNome/Razão Social:\nSOHO RESTAURANTE LTDA\nEndereço:\nAve Lafayete Coutinho 1010 - COMERCIO - Salvador - CEP: 40015-160 - BA\nBASE_CALCULO_RECUPERADA: 1.529,00\nNúmero da Nota:\n00069657\n\nNúmero da Nota:\nJOR 00069657\n\nData e Hora de Emissão:\n\n10/11/2026 10:53:41\nalvador Ao De qe icação:\n\nPREFEITURA MUNICIPAL DO SALVADOR O00SU6s7 Nota:\n\nECRETARIA MUNICIPAL DA FAZENDA Data e Hora de Emissão:\n10/11/2026 10:53:41\nOTA FISCAL DE SERVIÇOS ELETRÔNICA - Nota Salvador Mono de deificação:\nRPSNº 617831434795 Série 1, emitido em 10/11/2026\n\nPRESDAD RVIÇOS\n\nFICNPS\n0574.9765; 1\nNorêyRazão |] ;\nSER NTO - NO\nEndereçi\nAve Tancredo Neve8:90222\nE-mail Fe\nnotasfiscais rvdont m.br\nTOMADOR DE SERV s UIREN\nNome/Razão Social A\nSOHO RESTAURANTÉLTDA. go\n\nCPFICNPJ «fo\nE\n\n02.077.434/0001-15\n\nInscrição Municipal\n\n00.378.062/001-37 SENCONIO\n\nIA ODONTÓLOGICA LTDA to mársdo\n\n814 - CAMINHO DAS ÁRVORES - Salvador - CEP: 41820-021 - BA\n\nInscrição Municipal\n00.142.642/001-23\n\nEndereço º Ee\n\nAve Lafayete Coutinho 1010 MERCÍS Salva : 15-160/BA\n\nE-mail\n\nrhé)sohorestaurante. com.br é\n\nDISCRIMINAÇÃO DOS SERVÍIGOS . -\n\nPLANOS DE MEDICINA DE GRUPO INDIV. LE RA PRESTAÇÃO DE ASSISTÊNCIA MÉDICA, HOSPITALAR,\nODONTOLÓGICA E CONGENERES.. VALOR APR DO “DOS S: I85 (R$, 76,45)\n\nVALOR TOTAL DA NOTA = R$ 529,\nCNAE Ee\n\n6550200 - Planos de saúde E\n\nItem da Lista de Serviços E\n\n00422 - Planos de medicina de grupo ou individual e convênios para prestação de sistêrdi édi hospital odontológica e cong...|\n\nValor Total das Deduções (R$): Base de Cálculo (R$) Alíquota (%); alét.do ISS (Fº dito Nota Salvadêg (R$):\n\n0,00 1.529,00 500% .45 oo\n\nValor INSS (R$) Valor PIS (R$) Valor COFINS (R$): | Valor IR (R$) conti giais Oufefgeten íquido (R$)\n0,00 0,00 0,00 0,00 1.452,55\n\nAlíquota IBS (%) Valor IBS (R$) Alíquota CBS (%))\n\nalor CESTAS :\nEr\n\nOUTRAS INFORMAÇÕES\n\n- Esta Nota Salvador foi emitida com respaldo na Lei 7.186/2006\n\n- O código de serviço referente a esta Nota Salvador não gera crédito\n\n- Esta Nota Salvador substitui o RPS Nº 617831434795 Série 1, emitido em 10/11/2026\n\n- O ISS desta Nota Salvador será RETIDO pelo Tomador de Serviço que deverá recolher através da Guia de Nota Salvador\n\n- COMPETÊNCIA: 11/2026 (mês/ano)\n\n- Código de Tributação do Município: 0422-0/01 - Planos de medicina de grupo ou individual e convênios para prestação de assistência médica,\nhospitalar, odontológica, e congêneres\n\n- Os valores de PIS/COFINS referem-se aos Valores de Apuração Própria, conforme Nota Técnica nº 07 do IBS/CBS\n\nSSA_MARCA_AGUA_TOMADOR\nSSA_MARCA_AGUA_AVISO: Complemento do endereço do prestador ilegível sob a marca d'água (omitido) - conferir na nota\nSSA_DISCRIMINACAO_ILEGIVEL"


def _parse(monkeypatch, texto, nome):
    caminho = f"tests/{nome}.pdf"
    with open(caminho, "wb") as f:
        f.write(b"%PDF-1.4")
    monkeypatch.setattr("src.extractors.pdf_extractor.extract_text", lambda path: "")
    monkeypatch.setattr(SPPdfExtractor, "_extract_via_ocr", lambda self: texto)
    try:
        notas = SPPdfExtractor(caminho).parse_multiple()
    finally:
        os.remove(caminho)
    assert len(notas) == 1
    return notas[0]


def test_servdonto_69657_campos_impressos(monkeypatch):
    n = _parse(monkeypatch, MOCK_TEXT, "dummy_ssa_servdonto_69657")
    assert n.numero == "00069657"
    assert n.codigo_verificacao == "MMVBD6QC"
    assert n.data_emissao.strftime("%d/%m/%Y %H:%M:%S") == "10/11/2026 10:53:41"

    p = n.prestador
    assert p.cnpj_cpf == "05774975000271"
    assert p.inscricao_municipal == "0037806200137"
    assert p.razao_social == "SERVDONTO - PLANO DE ASSISTENCIA ODONTOLOGICA LTDA"
    assert p.endereco.logradouro == "Ave Tancredo Neves"
    assert p.endereco.numero == "002227"
    assert p.endereco.complemento is None  # "SALA 813 E 814" sob a marca d'água
    assert p.endereco.bairro == "CAMINHO DAS ARVORES"
    assert p.endereco.cep == "41820021"
    assert p.endereco.codigo_municipio == "2927408"

    t = n.tomador
    assert t.cnpj_cpf == "02077434000115"
    assert t.inscricao_municipal == "0014264200123"
    assert t.razao_social == "SOHO RESTAURANTE LTDA"
    assert t.endereco.logradouro == "Ave Lafayete Coutinho"
    assert t.endereco.numero == "1010"
    assert t.endereco.bairro == "COMERCIO"
    assert t.endereco.cep == "40015160"

    v = n.valores
    assert v.valor_servicos == pytest.approx(1529.00)
    assert v.base_calculo == pytest.approx(1529.00)
    assert v.valor_deducoes == pytest.approx(0.0)
    assert v.aliquota == pytest.approx(0.05)
    assert v.valor_iss == pytest.approx(76.45)
    assert v.iss_retido is True
    assert v.valor_iss_retido == pytest.approx(76.45)
    for campo in ("valor_inss", "valor_pis", "valor_cofins", "valor_ir", "valor_csll", "outras_retencoes"):
        assert getattr(v, campo) == pytest.approx(0.0), campo
    assert v.valor_liquido_nfse == pytest.approx(1452.55)

    assert n.discriminacao == "Serviços prestados conforme nota fiscal."
    assert any("Complemento do endereço do prestador" in a for a in n.avisos)
    assert any("Discriminação ilegível" in a for a in n.avisos)
    assert not any("Alíquota/Valor do ISS não confiáveis" in a for a in n.avisos)


def test_sem_marcador_grade_por_identidade_nao_roda(monkeypatch):
    """Gate: sem o marcador da marca d'água sobre o tomador, a grade
    ilegível continua como antes (zerada + aviso), sem ISS retido."""
    texto = MOCK_TEXT.replace(ssa_ma.MARCADOR_EVIDENCIA, "")
    v = _parse(monkeypatch, texto, "dummy_ssa_servdonto_69657_gate").valores
    assert v.iss_retido is False
    assert v.valor_iss == pytest.approx(0.0)


def test_grade_por_identidade_exige_as_duas_contas():
    assert ssa_ma.grade_por_identidade(MOCK_TEXT, 1529.0, 1529.0) == (0.05, 76.45, 1452.55)
    # Líquido que não fecha Serviços - ISS -> nada.
    assert ssa_ma.grade_por_identidade(MOCK_TEXT.replace("1.452,55", "1.452,65"), 1529.0, 1529.0) is None
    # Sem o texto fixo de ISS retido pelo tomador -> nada.
    assert ssa_ma.grade_por_identidade(MOCK_TEXT.replace("será RETIDO", "não será retido"), 1529.0, 1529.0) is None
    # Retenção federal lida diferente de zero -> nada.
    assert ssa_ma.grade_por_identidade(MOCK_TEXT.replace("0,00 0,00 0,00 0,00 1.452,55",
                                                          "0,00 9,00 0,00 0,00 1.452,55"), 1529.0, 1529.0) is None


def test_votacao_razao_corrige_letra_pelo_email():
    leituras = [
        "SERVBONTO - PLANO DE ASSISTENCIA ODONTOLOGICA LTDA\nnotasfiscaisgliservdonto, om.br",
        "SERVBONTO - PLANO DE ASSISTÊNCIA ODONTOLOGICA LTDA\nnotasfiscais)servdonto:com.br",
        "SERVDONTO - PEANO DE ASSISTENCIA ODONTÓLOGICA LTDA\nnotasfisca sir",
        "SERVBONTO - PLANO DE ASSISTENCIA ODONTÓLOGICA LTDA\n",
    ]
    assert ssa_ma.razao_votada(leituras) == "SERVDONTO - PLANO DE ASSISTENCIA ODONTOLOGICA LTDA"


def test_votacao_sem_maioria_nao_inventa():
    assert ssa_ma.votar(["A", "B"]) is None
    assert ssa_ma.votar(["A"]) is None
    assert ssa_ma.votar(["A", "A", "B"]) == "A"
    assert ssa_ma.votar_palavras(["SALA 913 E 814", "SALA 218 E 814"]) is None
