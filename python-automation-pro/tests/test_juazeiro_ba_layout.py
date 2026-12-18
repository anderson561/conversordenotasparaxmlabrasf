"""Juazeiro/BA (WebISS) - LAYOUT_JUAZEIRO.

Achado real 2026-12-17: "2026.11.30 - NFS 1032 - POLIMIX CONCRETO LTDA.pdf".
Pág. 1: NFS-e 2026100001032 (EC5L-NDKK), POLIMIX CONCRETO LTDA -> DELTALINE
SERVICOS LTDA, R$ 9.120,00, ISS 5% (R$ 456,00) não retido, líquido
R$ 9.120,00. A camada de texto é só CID, então a página chega pelo OCR - o
texto abaixo é o OCR real da página (`_ocr_page(0)`) e os recortes são os de
`juazeiro_nfse.ler_recortes` sobre o PDF real.

Antes: a página casava a DANFSe Nacional (pela "Chave de Acesso" impressa) e
a grade saía deslocada - ValorServicos/BaseCalculo/ValorLiquidoNfse 8664.00
(B.C. do IBS/CBS), ValorIss 9120.00, alíquota 0, item 03115, CNAE 0000000,
município Salvador e a chave de acesso como código de verificação.

Pág. 2: RPS (Recibo Provisório de Serviços) da Polimix - texto digital real
da página. Não é NFS-e: descartada, com o motivo explícito.
"""

import pytest

from src.extractors import juazeiro_nfse as juaz
from src.extractors.pdf_extractor import LAYOUT_JUAZEIRO, SPPdfExtractor
from src.transformers.abrasf_transformer import Abrasf201Transformer

OCR_PAGINA_1 = """MUNICÍPIO DE JUAZEIRO

Nota: 202610

Secretaria Municipal da Fazenda
Setor de Fiscalização s

Rua Dr. Pedro Borges Viana, nº 32, Centro - CEP 48.903-495, Juazeiro - Bahia - Brasil - Verificação
Fone: (74) 3612-3658 7 IDK

NOTA FISCAL DE SERVIÇOS ELETRÔNICA - NFS-e

Emissão (Horário de Brasília) Período de Competência o de Prestação do Serviço e
30/11/2026 12:46:55 11/2026 Juazeiro - BA Fes [mk

Reg. Especial Tributação Exigibilidade do ISS o |

rr em do

PRESTADOR DE SERVIÇOS
Razão Social

POLIMIX CONCRETO LTDA

Nome Fantasia Incentivador Cultural Simples Nacional
POLIMIX Não Não

CPF/CNPJ Inscrição Muni: Inscrição Estadual Fone/Fax E-mail

29.067.113/0359-09 9000070001 (87) 99121-2537 fiscalOpolimix.com.br

Endereço
Travessa A, 29, Distrito Industrial - CEP: 48909-757 - Juazeiro - BA

TOMADOR DE SERVIÇOS

Nome/Razão Social

DELTALINE SERVICOS LTDA

CPF/CNPJ Inscrição Muni:
01.813.680/0001-25 (71) 3244-1400 deltaline.controleOgmail.com

Inscrição Estadual Fone/Fax E-mail

Endereço
Rua Camboriú, 39 - IAPI - CEP: 40330-533 - Salvador - BA

SERVIÇO PRESTADO

0702 - Execução, por administração, empreitada ou subempreitada, de obras de construção civil, hidráulica ou elétrica e de outras obras semelhantes, inclusive sondagem, perfuração
de poços, escavação, drenagem e irrigação, terraplanagem, pavimentação, concretagem e a instalação e montagem de produtos, peças e equipamentos (exceto o fornecimento de
mercadorias produzidas pelo prestador de serviços fora do local da prestação dos serviços, que fica sujeito ao ICMS). CNAE: 4399199.

NBS: 101054000 - CST: 200 - Classificação Tributária: 200048 - Indicador de Operação: 020201.

DESCRIÇÃO DOS SERVIÇOS

PRESTAÇÃO DE SERVIÇO DE CONCRETAGEM
RUA LINHA FERREA, DISTRITO INDUSTRIAL, JUAZEIRO/BA

TRIBUTOS FEDERAIS

INSS (R$) IR (R$) PIS Próprio (R$) COFINS Próprio (R$) PIS/COFINS/CSLL Retido (R$) Outras Retenções (R$)

0,00 0,00 56,32 259,92 0,00 0,00
VALORES

Valor dos Serviços (R$) Deduções (R$) Desc. Cond. (R$) Desc. Incond. (R$) B.C. do ISS (R$) Alíquota ISS (%) ISS (R$) ISS Retido (R$)

9.120,00 0,00 0,00 0,00 9.120,00 5,00 456,00 dd

B.C. do IBS/CBS (R$) Alíquota IBS/CBS (%) Redução IBS/CBS (%) IBS (R$) CBS (R$) Valor Líquido (R$) Valor Total (R$)

8.664,00 0,10/0,90 40,00/40,00 5,20 46,79 9.120,00 9. 120,00

OUTRAS INFORMAÇÕES

Trib. aprox. R$ 1.226,64 Federal e R$ 456,00 Municipal. Fonte: IBPT [ABFBOF]

Construção Civil: Código da Obra: O - ART: O

Chave de Acesso da NFS-e Nacional: 29184071229067113035909202610000103226110057480898
Situação Tributária do PIS/COFINS Próprio: 01 - Operação Tributável com Alíquota Básica.

Tipo de Retenção do PIS/COFINS/CSLL: O - PIS/COFINS/CSLL Não Retidos.

Visualizado em: 30/11/2026 12:46:56 | Para validação desta NFSe acesse: http://juazeiroba. webiss.com.br/externo/nfse/validar
Esta NFS-e é autodeclaratória. Esta NFS-e foi emitida com respaldo no Decreto nº 681 de 08 de Agosto de 2023.

"""

RECORTES_PAGINA_1 = {
    'cabecalho_eng': [
        'Nota: 202610\n0001032\n‘6digo Verificacao\nEC5L-NDKK\n',
        'Nota: 202610\n0001032\n‘6digo Verificacao\nEC5L-NDKK\n',
    ],
    'cabecalho_por': [
        'Nota: 202610\n0001032 |\nódigo Verificação\nECSL-NDKK\n',
        'Nota: 202610\n0001032\nódigo Verificação\nECSE-NDKK\n',
    ],
    'faixa': [
        'Emissão (Horário de Brasília) Período de Competência Município de Prestação do Serviço\n30/11/2026 12:46:55 11/2026 Juazeiro - BA\n\nReg. Especial Tributação Exigibilidade do ISS\n\nNenhum Exigível em Juazeiro\n',
        'Emissão (Horário de Brasília) Período de Competência Município de Prestação do Serviço\n30/11/2026 12:46:55 11/2026 Juazeiro - BA\n\nReg. Especial Tributação Exigibilidade do ISS\n\nNenhum Exigível em Juazeiro\n',
    ],
    'im_prestador': [
        '9000070001',
    ],
    'im_tomador': [
        '',
    ],
}

TEXTO_PAGINA_2_RPS = """RECIBO PROVISÓRIO DE SERVIÇOS

Impresso em: 30/11/26 10:37:41

PRESTADOR DO SERVIÇO

Nº RPS
001032

Série
26

Data da Emissão
30/11/2026

RPS Pagína 1 de 1

CNPJ:
Razão Social:
Endereço:
Bairro:
Município:
E-Mail:

29.067.113/0359-09
POLIMIX CONCRETO LTDA
Centro Industrial São Francisco
João Paulo II
JUAZEIRO
pez@polimix.com.br

CPF/CNPJ:
Razão Social:
End. Fiscal:
Bairro:
Município:
E-Mail:

01.813.680/0001-25
DELTALINE SERVICOS LTDA
RUA CAMBORIU
IAPI
SALVADOR
valdirbrandao59@gmail.com

End. Cobrança: RUA CAMBORIU
Bairro:
Município:

DISTRITO IAPI
SALVADOR

Inscrição Estadual:

ISENTO

Insc. Municipal: 1276590001

TOMADOR DO SERVIÇO

Inscrição Estadual:

OBSERVAÇÕES

Nº:
UF:
CEP:
Telefone:

29 30
BA
48908-000
(87) 9912-12537

Insc. Municipal:
RG:

Nº:
UF:
CEP:
Telefone:

39
BA
40330-533
(71)993318396

Nº:
UF:
CEP:

39
BA
40330-533

Base ISS:
Valor ISS:
Vlr. retenção ISS:
Alíquota ISS (%):
Aliq. ded pref. (%):
Vlr. Ded. Pref.:
Vlr. Material:
Vlr. Serviço:

9.120,00
456,00
0,00
5,00
0,00
0,00
0,00
9.120,00

B. PIS e COFINS:

PIS:
COFINS:

Aliq.
Aliq.

0,65%
3,00%

B. IBS e CBS:
IBS:

Aliq.
Aliq.

CBS:

0,1%

0,9%

Fatura PEZ001032
Prazo: 10 DIA(S) Fora Semana
Líquido: 9.120,00
Condições: Multa de 2% após Vencimento: R$ 182,40
Acréscimo de R$ 24,32 por dia de atraso, após o vencimento

Vencimento: 10/12/2026
Banco Itau

Nº Contrato: PX-PEZ-002136-0

8.664,00
56,32
259,92

8.347,76

4,17
37,56

CST: 200

cClassTrib: 200046

Indicador Operação: 020201

CST Regular:

cClassTrib Regular:

Vlr. Aprox. tributos com base Lei 12741/2012:

1.226,64

Descrição

Valor Unitário

Quantidade

Valor Total

SERVIÇOS

Adicional de domingo
 [24] OS - 3737

Adicional por KM rodado
 [24] OS - 3738

420,00

150,00

16,00

16,00

6.720,00

2.400,00

Valor Total da Nota

9.120,00

SERVIÇOS NÃO SUJEITOS A RETENÇÃO: INSS - IN 2.110/2022, ART. 130, § 1º INCISO IV.
IRRF - RIR/2018, ART. 714, § 1º
CONTRIBUIÇÕES SOCIAIS (PIS/COFINS/CSLL), - IN SRF Nº 459/2004, ART. 1º.

07.02
Este RPS é emitido em caráter provisório, não tem validade fiscal e deverá ser convertido em Nota Fiscal Eletrônica no prazo legal em acordo 
com esta prefeitura.

SERVIÇO DE EXECUÇÃO POR ADMINISTRAÇÃO, EMPREITADA OU SUBEMPREITADA, OBRAS DE CONSTRUÇÃO CIVIL

Local da Obra
Endereço: RUA LINHA FERREA

CEI/CNO:

Bairro:

DISTRITO INDUSTRIAL

Nº INSC. OBRA:

DESCRIÇÃO DO CLIENTE:

Município JUAZEIRO

CEP:

138

Nº:
48903-970

"""


def _nota():
    return juaz.extrair(OCR_PAGINA_1, RECORTES_PAGINA_1)


def test_detecta_layout_juazeiro():
    ex = SPPdfExtractor("tests/nao_existe_juazeiro.pdf")
    assert ex._detect_layout_page(OCR_PAGINA_1) == LAYOUT_JUAZEIRO
    ex.raw_text = OCR_PAGINA_1
    assert ex._detect_layout() == LAYOUT_JUAZEIRO


def test_gate_nao_casa_rps_nem_juazeiro_do_norte():
    assert not juaz.eh_template(TEXTO_PAGINA_2_RPS)
    assert not juaz.eh_template(OCR_PAGINA_1.replace("MUNICÍPIO DE JUAZEIRO", "MUNICÍPIO DE JUAZEIRO DO NORTE"))


def test_valores_nota_1032():
    v = _nota().valores
    assert v.valor_servicos == pytest.approx(9120.00)
    assert v.base_calculo == pytest.approx(9120.00)
    assert v.aliquota == pytest.approx(0.05)
    assert v.valor_iss == pytest.approx(456.00)
    assert v.iss_retido is False
    assert v.valor_iss_retido == 0.0
    # Valor Líquido impresso; a B.C. do IBS/CBS (8.664,00) não entra em lugar nenhum.
    assert v.valor_liquido_nfse == pytest.approx(9120.00)
    assert v.valor_deducoes == 0.0
    # PIS/COFINS "Próprio" (56,32 / 259,92) não são retenção.
    assert (v.valor_pis, v.valor_cofins, v.valor_csll, v.valor_inss, v.valor_ir) == (0.0, 0.0, 0.0, 0.0, 0.0)
    assert v.valor_contribuicoes_sociais_retidas == 0.0
    assert v.outras_retencoes == 0.0


def test_identificacao_e_entidades_nota_1032():
    n = _nota()
    assert n.avisos == []
    assert n.numero == "2026100001032"
    assert n.codigo_verificacao == "EC5L-NDKK"
    assert n.data_emissao.strftime("%d/%m/%Y %H:%M:%S") == "30/11/2026 12:46:55"
    assert (n.competencia.year, n.competencia.month) == (2026, 11)
    assert n.servico_codigo == "0702"
    assert n.codigo_cnae == "4399199"
    assert n.discriminacao == "PRESTAÇÃO DE SERVIÇO DE CONCRETAGEM RUA LINHA FERREA, DISTRITO INDUSTRIAL, JUAZEIRO/BA"
    assert n.optante_simples is False
    assert n.incentivador_cultural is False
    assert n.municipio_prestacao == ("Juazeiro", "BA")

    p = n.prestador
    assert (p.cnpj_cpf, p.inscricao_municipal, p.razao_social) == ("29067113035909", "9000070001", "POLIMIX CONCRETO LTDA")
    e = p.endereco
    assert (e.logradouro, e.numero, e.bairro, e.cep, e.municipio, e.uf, e.codigo_municipio) == (
        "Travessa A", "29", "Distrito Industrial", "48909757", "Juazeiro", "BA", "2918407")

    t = n.tomador
    assert (t.cnpj_cpf, t.inscricao_municipal, t.razao_social) == ("01813680000125", None, "DELTALINE SERVICOS LTDA")
    e = t.endereco
    assert (e.logradouro, e.numero, e.bairro, e.cep, e.municipio, e.uf) == (
        "Rua Camboriú", "39", "IAPI", "40330533", "Salvador", "BA")


def test_sem_recortes_codigo_verificacao_vira_sentinela_com_aviso():
    """Sem as leituras do cabeçalho o código de verificação não é
    inventado; o número sai da chave de acesso (CNPJ conferido)."""
    n = juaz.extrair(OCR_PAGINA_1, {})
    assert n.codigo_verificacao == juaz.SENTINELA_CODIGO_VERIFICACAO
    assert n.numero == "2026100001032"
    assert any("Código de Verificação" in a for a in n.avisos)


def test_codigo_verificacao_divergente_vira_sentinela():
    rec = dict(RECORTES_PAGINA_1)
    rec["cabecalho_eng"] = [RECORTES_PAGINA_1["cabecalho_eng"][0],
                            RECORTES_PAGINA_1["cabecalho_eng"][1].replace("EC5L", "ECSL")]
    n = juaz.extrair(OCR_PAGINA_1, rec)
    assert n.codigo_verificacao == juaz.SENTINELA_CODIGO_VERIFICACAO
    assert any("divergentes do Código de Verificação" in a for a in n.avisos)


def test_pdf_1032_gera_so_a_nota_da_pagina_1_e_descarta_o_rps(monkeypatch):
    """Caminho do parse_multiple: pág. 1 (OCR) vira a nota de Juazeiro; a
    pág. 2 (RPS) é descartada com o motivo explícito."""
    monkeypatch.setattr("src.extractors.pdf_extractor.extract_text",
                        lambda path: OCR_PAGINA_1 + "\x0c" + TEXTO_PAGINA_2_RPS)
    monkeypatch.setattr(juaz, "ler_recortes", lambda pdf, idx: RECORTES_PAGINA_1)
    ex = SPPdfExtractor("tests/nao_existe_juazeiro.pdf")
    notas = ex.parse_multiple()
    assert len(notas) == 1
    nota = notas[0]
    assert nota.pagina_origem == 1
    assert nota.numero == "2026100001032"
    assert nota.valores.valor_liquido_nfse == pytest.approx(9120.00)
    assert ex.invalid_pages == [{"page": 2, "reason": "RPS (Recibo Provisório de Serviços) - não é NFS-e"}]

    xml = Abrasf201Transformer().transform(nota)
    for tag, valor in (("ValorServicos", "9120.00"), ("BaseCalculo", "9120.00"), ("ValorIss", "456.00"),
                       ("ValorLiquidoNfse", "9120.00"), ("IssRetido", "2"), ("ItemListaServico", "0702"),
                       ("CodigoCnae", "4399199"), ("MunicipioIncidencia", "2918407"),
                       ("CodigoVerificacao", "EC5L-NDKK")):
        assert f"<{tag}>{valor}</{tag}>" in xml


def test_rps_so_com_titulo_nao_muda_o_motivo(monkeypatch):
    """O motivo "RPS" exige o título E a frase de caráter provisório."""
    so_titulo = TEXTO_PAGINA_2_RPS.replace("Este RPS é emitido em caráter provisório", "")
    monkeypatch.setattr("src.extractors.pdf_extractor.extract_text", lambda path: so_titulo)
    ex = SPPdfExtractor("tests/nao_existe_juazeiro.pdf")
    assert ex.parse_multiple() == []
    assert ex.invalid_pages == [{"page": 1, "reason": "Layout não reconhecido"}]
