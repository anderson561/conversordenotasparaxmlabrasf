# -*- coding: utf-8 -*-
r"""DANFSe v2.0 de Fortaleza/CE ("Sistema Próprio do Município"), ESCANEADA —
notas nº 12901 e nº 19900, MEDISERVICE OPERADORA DE PLANOS DE SAUDE S.A. ->
SINDICATO DOS DELEGADOS DE CARREIRA DO ESTADO (achado real 2026-12-07).

Antes: alíquota 0 (impresso "2,00", sem "%"), item 3115 (impresso "Código de
Tributação 042201/001" = 4.22), tomador com CNPJ zerado (tinta clara:
"73.293 696" / "73.303 698"), prestador da nº 19900 sem município/CEP
("FORTALEZAICE", "2304400160811-341"), endereço "Rus ... Banis", ano da
discriminação "202€"/"2028" e, na nº 12901, BC/Líquido 1.958,00 (impresso
1.968,00 = 39,36 / 2%).

Os textos abaixo são o OCR REAL das páginas (saída de `_extract_via_ocr`),
incluindo as linhas sintéticas `DFV2FZ_*` das releituras por recorte.
"""
import os

import pytest

from src.extractors import danfse_v2_fortaleza as dfz
from src.extractors.pdf_extractor import SPPdfExtractor

OCR_12901 = 'C\nCHAVE DE ACESSO DA NFS-E\n23044001257746455001492000000001290126080617600263\nNÚMERO DA NFS-E\n12001\nNÚMERO DA DPS\n12901\nEMITENTE DA NFS-E\nPrestador\n\nDANFSe v2.0\nDocumento Auxiliar da NFS-e\nCOMPETÊNCIA DA NFS-E\n19/08/2026\nSÉRIE DA DPS\n1\nSITUAÇÃO DA NFS-E\nNFS-e Gerada\n\nDATA E HORA DA EMISSÃO DA NFS-E\n19/08/2026 00:52:31\nDATA E HORA DA EMISSÃO DA DPS\n19/08/2026 00:52:31\nFINALIDADE\nNFS-e Regular\n\nMunicípio: FORTALEZA/CE\nAmbiente Gerador: Sistema Próprio do Municip\nTipo de Ambiente: Produção\nA autenticidade desta NFS-e pods sor verificada pala\nloitura deste código QR ou pola consulta da chave de\nacesso no portal nacional\n\nPRESTADOR/FORNECEDOR\nNome/Nome Empresarial\nMEDISERVICE OPERADORA DE PLANOS DE SAUDE S.A.\nEndereço\nAV WASHINGTON SOARES, 3663, SALA 1001, TORRE 1, EDSON QUEIROZ\nSimples Nacional da Data de Competência\nNão Optante\n\nCNPJICPFINIF\n57.746 .455/0014-02\nRegime de Apuração Tributária pelo SN\n\nIndicador Municipal (Inscrição)\n11005149\nMunicípio/Sigla UF\nFORTALEZA/CE\nE-mail\ndependenciaQbradescoseguros com.br\n\nTelefone\n(21)3166-4805\nCódigo IBGE/CEP\n2304400/60811-341\n\nTOMADOR/ADQUIRENTE\nNome/Nome Empresarial\nSINDICATO DOS DELEGADOS DE CARREIRA DO ESTADO\nEndereço\nRua Rua Direita da Piedade, 11, 11, Barris\n\nCNPJICPFANIF\n73.293 696/0001-37\n\nIndicador Municipal (Inscrição)\nMunicípio/Sigla UF\nSALVADORIBA\nE-mail\nadministralivol)adpeb com.br\n\nTelefone\nCódigo IBGE/CEP\n2927408/40070-190\n\nDESTINATÁRIO DA OPERAÇÃO NÃO IDENTIFICADO NA NFS-e\n\nINTERMEDIÁRIO DA OPERAÇÃO NÃO IDENTIFICADO NA NFS-e\n\nSERVIÇO PRESTADO\nPLANOS DE SAUDE/PLANOS DE SAUDE\nDescrição do Serviço\nServ de Operação de Planos Odontologicos 9 202€\n\nCódigo de Tributação\n042201/001\n25.\n\nCódigo da NBS\n10801000\n\nLocal da Prestação/Sigla UF/Pais\nFORTALEZA\n\nTRIBUTAÇÃO MUNICIPAL (ISSQN)\nRegime Especial de Tributação do ISSQN\nBenefício Municipal\nBC ISSQN\nR$ 1.958,00\n\nTipo de Tributação do ISSQN\nOperação Tributável\nTipo de Imunidade do ISSQN\nCálculo do BM\nAlíquota Aplicada\n2,00\n\nMunicipio/Sigla UF/Pais de Incidência do ISSQN\nFORTALEZA/CE\nSuspensão da Exigibilidade do ISSQN\nTotal Deduções / Reduções\nRetenção do ISSQN\nNão Retido\n\nNúmero Processo Suspensão\nDesconto Incondicionado\nISSQN Apurado\nR$39,36\n\nTRIBUTAÇÃO FEDERAL (EXCETO CBS)\nPIS - Débito Apuração Própria\nR$000\n\nIRRF\nCOFINS - Débito Apuração Própria\nR$ 0,00\n€\n\nContribuição Previdenciária » Retida\nDescrição Contrib. Sociais - Retidas\n(o)\n\nContribuições Sociais - Retidas\n\nTRIBUTAÇÃO IBS/CBS\nExclusões e Reduções da Base de Cálculo\nR$39,26\nAlig. Efetiva Municipal - IBS\nValor Total Apurado - IBS\n\nCSTicClassTrib\n011/011002\nBase de Cálculo Após Exclusões e\nR$ 1.928,84\nValor Apurado Municipal - IBS\nAlíquota - CBS\n\nIndicador de Operação/Código IBGE Incidência/Município Incidância/Sigla UF\n100301/2927408/SALVADOR/BA\nRed. Alíquota IBS/Red. Aliquota CBS\nR$ 9,00\nAliq Efetiva Estadual -IBS\nAlíquota Efetiva - CBS\n.\n\nAlíquota - IBS UF/IBS Mun\n0,00\nValor Apurado Estadual - IBS\nValor Total Apurado - CBS\n-\n4\n\nVALOR TOTAL DA NFS-E\nTotal das Retenções (ISSQN/Federais)\nR$0,00\n\nVALOR DA OPERAÇÃOISERVIÇO\nR$ 1.968,00\nVALOR LÍQUIDO DA NFS-e\nR$ 1.958,00\n\nDesconto Incondicionado\nTotal do IBS/CBS\nVALOR LÍQUIDO DA NFS-e + IBS/CBS\nR$ 1.858,00\nR$ 0,00\n\nDesconto Condicionado\n\nINFORMAÇÕES COMPLEMENTARES\n1- Uma via desta Nota Fiscal será enviada através do e-mail fornecido pelo Tomador dos Serviços, no sítio http://iss fortaleza.ce gov.br\n2- A autenticidade desta Nota Fiscal poderá ser validada no sile hittp:/Ãss.fortaleza.ce gov.br/, com a utilização do Código de Verificação.\nTotais Aproximados dos Tributos cfe, Lei nº 12.741/2012: Federais: R$ 0,00 ; Estaduais: R$ 0,00 ; Municipais: R$ 39,35\nDATA DA CIENTIFICAÇÃO:\n\nIDENTIFICAÇÃO E ASSINATURA:\n\nNº NFS-e/CHAVE NFS-e:\n12901/23044001257746455001492000000001290126080617600253\nDFV2FZ_TOMADOR_CNPJ: 73393696000137\nDFV2FZ_TOMADOR_ENDERECO: Rua Rua Direita da Piedade, 11, 11, Barris\nDFV2FZ_DESCRICAO_PERIODO: 9 2026.'

OCR_19900 = 'E\n&\nVi\nCHAVE DE ACESSO DA NFS-E\n23044001257746455001492000000001990026100824170673\nNÚMERO DA NFS-E\n19900\nNÚMERO DA DPS\n19900\nEMITENTE DA NFS-E\nPrestador\n\nDANFSe v2.0\nDocumento Auxiliar da NFS-e\nCOMPETÊNCIA DA NFS-E\n17/10/2026\nSÉRIE DA DPS\n1\nSITUAÇÃO DA NFS-E\nNFS-e Gerada\n\nDATA E HORA DA EMISSÃO DA NFS-E\n27/10/2026 10:11:06\nDATA E HORA DA EMISSÃO DA DPS\n27/10/2026 10:11:06\nFINALIDADE\nNFS-e Regular\n\nMunicípio: FORTALEZA/CE\nAmtverte Geracor Sistema Prógro do Municipio\nA autenticidade desta NFS-s pode sor verificada pola\nleitura deste código QR ou pels consulta da chave di\nDt\n\nPRESTADOR/FORNECEDOR\nNome/Nome Empresarial\nMEDISERVICE OPERADORA DE PLANOS DE SAUDE S.A.\nEndereço\nAV WASHINGTON SOARES, 3663, SALA 1001, TORRE 1, EDSON QUEIROZ\nSimples Nacional da Data de Competência\nNão Optante\n\nCNPJICPFINIF\n57.746.455/0014-92\nRegime de Apuração Tributária pelo SN\n-\n\nIndicador Municipal (Inscrição)\n11005149\nMunicíplo/Sigla UF\nFORTALEZAICE\nE-mail =\ndependenciaQBbradescoseguros.com.br\n\nTelefone\n(21)3166-4805\nCódigo IBGEICEP\n2304400160811-341\n\nTOMADOR/ADQUIRENTE\nNome/Nome Empresarial\nSINDICATO DOS DELEGADOS DE CARREIRA DO ESTADO\nEndereço\nRus Rua Direita da Piedade, 11, 11, Banis\n\nCNPJICPFINIF\n73.303 698/0001-37\n\nIndicador Municipal (Inscrição)\nMunicípio/Sigla UF\nSALVADOR/BA\nE-mail\nadministrativo) adpeb com.br\nO\n\nTelefone\nCódigo IBGEICEP\n2927408/40070-190\n\nDESTINATÁRIO DA OPERAÇÃO NÃO IDENTIFICADO NA NFS-e\n\nINTERMEDIÁRIO DA OPERAÇÃO NÃO IDENTIFICADO NA NFS-e\n\nSERVIÇO PRESTADO\nPLANOS DE SAUDE/PLANOS DE SAUDE\nDescrição do Serviço\nServ de Operacao de Planos Odontologicos 11 2028.\n\nCódigo de Tributação\n042201/001\n\nCódigo da NBS\n109101000\n\nLocal da Prestação/Sigla UF/País\nFORTALEZA\n\nTRIBUTAÇÃO MUNICIPAL (ISSQN)\nRegime Especial de Tributação do ISSQN\nBenefício Municipal\nBC ISSQN\nR$ 2.000,80\n\nTipo de Tributação do I55QN\nOperação Tribulável\nTipo de Imunidade do ISSQN\nCálculo do BM\nAlíquota Aplicada\n2,00\nO Sa aid\n\nMunicípio/Sigla UF/Pais de Incidência do ISSQN\n,\nFORTALEZAICE\nSuspensão da Exigibilidade do ISSQN\nTotal Deduções | Reduções\nRetenção do ISSQN\nNão Retido\n\nNúmero Processo Suspensão\nDesconto Incondicionado\nISSQN Apurado\nR$ 40,02\n\nTRIBUTAÇÃO FEDERAL (EXCETO CBS)\nPIS - Débito Apuração Própria\n“COFINS - Débito Apuração Própria\nR$000\n\nIRRF\nR$ 0,00\n\nContribuição Previdenciária - Retida\nDescrição Contrib. Sociais - Retidas\no\n\nContribuições Sociais - Relidas\n\nTRIBUTAÇÃO IBS/CBS\nExclusões e Reduções da Base de Cálculo\nR$40.02\nAlig. Efetiva Municipal - IBS\nValor Total Apurado - I8S\n\nCSTicClassTrib\n820820001\nBaso de Cálculo Após Exclusõos e\nR$ 1.960,78\nValor Apurado Municipal -IBS\nAlíquota - CBS\nE\n\nIndicador de Operação/Código IBGE Incidância/Município IncidêncialSigla UF\n100301/2927405/SALVADORIBA\nRed, Alíquota IBS/Red, Aliquota CBS\nfeto\nAliq Efetiva Estadual -IBS\nAlíquota Efetiva - CBS\n\nAlíquota - I2S UFIBS Mun\n0.00\nValor Apurado Estadual - IBS\nValor Total Apurado - CES\n\nVALOR TOTAL DA NFS-E\nTotal das Retenções (ISSQN/Federais)\nR$ 0,00\n\nVALOR DA OPERAÇÃO/SERVIÇO\nR$ 2.000,80\nVALOR LÍQUIDO DA NFS-e\nR$ 2.000,80\n\nDesconto Incondicionado\nTotal do IBSÍCBS 4\nR$0,00 f\na ii\n\nDesconto Condicionado\nVALOR LÍQUIDO DA NFS-s + IBSICES\nR$ 2.000,80\n\nINFORMAÇÕES COMPLEMENTARES\n1- Uma via desta Nota Fiscal será enviada através do e-mail fornecido pelo Tomador dos Serviços, no sítio http://iss fortaleza.ce gov br\n2- À autenticidade desta Nota Fiscal poderá ser validada no site http:/fss fortaleza ce gov.br/, com a utilização do Código de Verificação.\nTotais Aproximados dos Tributos cfe. Lei nº 12.741/2012: Federais: R$ 0,00 ; Estaduais: R$ 0,00 ; Municipais: R$ 40,02\nDATA DA CIENTIFICAÇÃO:\n\nIDENTIFICAÇÃO E ASSINATURA:\n\nNº NFS-e/CHAVE NFS-e:\n00000001940026100824170573\n10900/2304400125774045500 14!\nDFV2FZ_TOMADOR_CNPJ: 73393696000137\nDFV2FZ_TOMADOR_ENDERECO: Rus Rua Direita da Piedade, 11, 11, Barris\nDFV2FZ_DESCRICAO_PERIODO: 11 2026.'


def _parse(monkeypatch, texto, nome):
    caminho = f"tests/{nome}"
    with open(caminho, "wb") as f:
        f.write(b"%PDF-1.4")
    monkeypatch.setattr("src.extractors.pdf_extractor.extract_text", lambda path: "")
    monkeypatch.setattr(SPPdfExtractor, "_extract_via_ocr", lambda self: texto)
    try:
        notas = SPPdfExtractor(caminho).parse_multiple()
    finally:
        if os.path.exists(caminho):
            os.remove(caminho)
    assert len(notas) == 1
    return notas[0]


PRESTADOR_CNPJ = "57746455001492"
TOMADOR_CNPJ = "73393696000137"


def _comuns(nota):
    assert nota.prestador.cnpj_cpf == PRESTADOR_CNPJ
    assert nota.prestador.inscricao_municipal == "11005149"
    assert nota.prestador.razao_social == "MEDISERVICE OPERADORA DE PLANOS DE SAUDE S.A."
    pe = nota.prestador.endereco
    assert (pe.municipio, pe.uf, pe.codigo_municipio, pe.cep) == ("FORTALEZA", "CE", "2304400", "60811341")
    assert (pe.logradouro, pe.numero, pe.bairro) == ("AV WASHINGTON SOARES", "3663", "EDSON QUEIROZ")
    assert nota.prestador.email == "dependencia@bradescoseguros.com.br"
    assert nota.tomador.cnpj_cpf == TOMADOR_CNPJ
    assert nota.tomador.razao_social == "SINDICATO DOS DELEGADOS DE CARREIRA DO ESTADO"
    te = nota.tomador.endereco
    assert (te.logradouro, te.numero, te.complemento, te.bairro) == ("Rua Rua Direita da Piedade", "11", "11", "Barris")
    assert (te.municipio, te.uf, te.codigo_municipio, te.cep) == ("SALVADOR", "BA", "2927408", "40070190")
    assert nota.servico_codigo == "0422"
    v = nota.valores
    assert v.aliquota == pytest.approx(0.02)
    assert not v.iss_retido
    assert (v.valor_ir, v.valor_inss, v.valor_pis, v.valor_cofins, v.valor_csll) == (0, 0, 0, 0, 0)
    assert v.valor_deducoes == 0 and v.desconto_incondicionado == 0


def test_nota_12901(monkeypatch):
    nota = _parse(monkeypatch, OCR_12901, "dummy_fortaleza_12901.pdf")
    _comuns(nota)
    assert nota.numero == "12901"
    assert nota.data_emissao.strftime("%d/%m/%Y %H:%M:%S") == "19/08/2026 00:52:31"
    assert nota.competencia.strftime("%d/%m/%Y") == "19/08/2026"
    assert nota.discriminacao.endswith("Planos Odontologicos 9 2026.")
    v = nota.valores
    # BC e Líquido lidos 1.958,00; 1.968,00 x 2% = 39,36 (ISSQN Apurado).
    assert (v.valor_servicos, v.base_calculo, v.valor_liquido_nfse, v.valor_iss) == (1968.0, 1968.0, 1968.0, 39.36)
    assert any("fecha BC x alíquota" in a for a in nota.avisos)
    # e-mail do tomador lido "administralivol)adpeb com.br": não vira e-mail.
    assert nota.tomador.email is None


def test_nota_19900(monkeypatch):
    nota = _parse(monkeypatch, OCR_19900, "dummy_fortaleza_19900.pdf")
    _comuns(nota)
    assert nota.numero == "19900"
    assert nota.data_emissao.strftime("%d/%m/%Y %H:%M:%S") == "27/10/2026 10:11:06"
    assert nota.competencia.strftime("%d/%m/%Y") == "17/10/2026"
    assert nota.discriminacao == "Serv de Operacao de Planos Odontologicos 11 2026."
    v = nota.valores
    assert (v.valor_servicos, v.base_calculo, v.valor_liquido_nfse, v.valor_iss) == (2000.8, 2000.8, 2000.8, 40.02)
    assert any('"Rus"' in a for a in nota.avisos)


def test_sem_releitura_cnpj_do_tomador_fica_zerado_com_aviso(monkeypatch):
    texto = "\n".join(l for l in OCR_19900.split("\n") if not l.startswith(dfz.MARC_TOMADOR_CNPJ))
    nota = _parse(monkeypatch, texto, "dummy_fortaleza_19900_sem_cnpj.pdf")
    assert nota.tomador.cnpj_cpf == "00000000000000"
    assert any("CNPJ do tomador ilegível" in a for a in nota.avisos)


def test_votacao_das_releituras():
    # CNPJ: só leituras válidas no DV, de 2+ zooms, e um único válido.
    assert dfz.votar_cnpj([(3, "73.393 698/0001-37"), (3, "73.393.696/0001-37"),
                           (4, "73.393.696/0001-37")]) == TOMADOR_CNPJ
    assert dfz.votar_cnpj([(3, "73.393.696/0001-37"), (3, "73.393.696/0001-37")]) is None
    # Período: último "<mês> <ano>" com lixo depois; empate = nada.
    assert dfz.votar_periodo([(3, "x 11 2026. |"), (4, "x 11 2026, cm aaa"), (5, "x 11 2025.")]) == "11 2026."
    assert dfz.votar_periodo([(3, "x 11 2026."), (4, "x 11 2025.")]) is None


def test_gate_nao_pega_outra_danfse_v2():
    assert dfz.eh_danfse_v2_fortaleza(OCR_12901) and dfz.eh_danfse_v2_fortaleza(OCR_19900)
    outra = OCR_19900.replace("042201/001", "04.22.01/-")
    assert not dfz.eh_danfse_v2_fortaleza(outra)
    outra = OCR_19900.replace("23044001257746455001492000000001990026100824170673",
                              "29274081257746455001492000000001990026100824170673")
    assert not dfz.eh_danfse_v2_fortaleza(outra)
