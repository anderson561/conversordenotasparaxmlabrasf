# -*- coding: utf-8 -*-
r"""Conjunto de Dados (leiaute 129 do Domínio): retenção PIS/COFINS/CSLL
COMBINADA ("Contribuições Sociais - Retidas", sem abertura individual) sai em
`ValorCsll`, não em `OutrasRetencoes`.

Achado real 2026-12-04: NFS-e nº 6041 (DANFSe v2.0 digital, Rio de Janeiro/RJ,
LM VENTURES 25.308.696/0001-49 -> Soho Restaurante 02.077.434/0001-15).
A nota imprime "Contribuições Sociais - Retidas" R$ 31,16 ("PIS/COFINS/CSLL
Retidos"), IRRF 10,05, ISS 33,50 não retido, líquido 628,79. O conjunto 111
("NFST-e Salvador - Tomador v3 CRF-CSLL") nunca lê `OutrasRetencoes`; o CRF é
ativado por `ValorCsll > 0`, e a convenção já validada no Domínio (Salvador)
é a PCC inteira em `ValorCsll` com `ValorPis`/`ValorCofins` zerados. Antes,
o conjunto saía com Pis/Cofins/Csll 0,00 e OutrasRetencoes 31,16 - a
retenção sumia na importação.

"PIS/COFINS - Débito Apuração Própria" (R$ 4,36 / R$ 20,10) são apuração
própria do prestador, não retenção - continuam fora dos campos retidos.

A saída ABRASF NÃO muda (continua somando a PCC em `OutrasRetencoes`).
Texto REAL extraído via pdfminer do PDF da nota (não digitado à mão).
"""
import os
import xml.etree.ElementTree as ET

import pytest

from src.extractors.pdf_extractor import SPPdfExtractor
from src.models.nfse_models import Endereco, Entidade, Nfse, Valores
from src.transformers.abrasf_transformer import Abrasf201Transformer
from src.transformers.conjunto_dados_transformer import ConjuntoDadosTransformer

TEXTO_6041 = 'DANFSe v2.0\nDocumento Auxiliar da NFS-e\n\nMunicípio: RIO DE JANEIRO / RJ\n\nAmbiente Gerador: 2\nTipo de Ambiente: 1\n\nCHAVE DE ACESSO DA NFS-E\n33045572225308696000149000000000604126115818519833\nNÚMERO DA NFS-E\n6041\n\nCOMPETÊNCIA DA NFS-E\n30/11/2026\n\nNÚMERO DA DPS\n5342\n\nEMITENTE DA NFS-E\nPrestador\n\nPRESTADOR / FORNECEDOR\n\nSÉRIE DA DPS\n10\n\nSITUAÇÃO DA NFS-E\nNFS-e Gerada\n\nCNPJ / CPF / NIF\n25.308.696/0001-49\n\nNome / Nome Empresarial\nLM VENTURES GESTAO EMPRESARIAL LTDA\n\nEndereço\nRUA VOLUNTARIOS DA PATRIA, 00045, BOTAFOGO\n\nSimples Nacional na Data de Competência\nNão Optante\n\nRegime de Apuração Tributária pelo SN\n-\n\nTOMADOR / ADQUIRENTE\n\nNome / Nome Empresarial\nSoho Restaurante Ltda\n\nCNPJ / CPF / NIF\n02.077.434/0001-15\n\nEndereço\nAvenida Lafayete Coutinho, 1010, Pier D, Comercio\n\nDATA E HORA DA EMISSÃO DA NFS-E\n30/11/2026 17:46:46\n\nDATA E HORA DA EMISSÃO DA DPS\n30/11/2026 17:46:31\n\nFINALIDADE\n-\n\nIndicador Municipal (Inscrição)\n-\nMunicípio / Sigla UF\nRio de Janeiro / RJ\n\nE-mail\nadm@risposta.com.br\n\nIndicador Municipal (Inscrição)\n-\nMunicípio / Sigla UF\nSalvador / BA\n\nE-mail\nfinanceiro@sohorestaurante.com.br\n\nA autenticidade desta NFS-e pode ser verificada\npela leitura deste código QR ou pela consulta da\nchave de acesso no portal nacional da NFS-e\n\nTelefone\n(21) 96775-1980\nCódigo IBGE / CEP\n3304557 / 22270-900\n\nTelefone\n(71) 98609-6814\nCódigo IBGE / CEP\n2927408 / 40015-160\n\nSERVIÇO PRESTADO\n\nCódigo de Tributação Nacional / Municipal\n17.01.01 / 001\n\nCódigo da NBS\n1.1502.90.00\n\nLocal da Prestação / Sigla UF / País\nSalvador / BA / BR\n\nDESTINATÁRIO DA OPERAÇÃO NÃO IDENTIFICADO NA NFS-e\n\nINTERMEDIÁRIO DA OPERAÇÃO NÃO IDENTIFICADO NA NFS-e\n\nAssessoria ou consultoria de qualquer natureza, não especificada.\nDescrição do Serviço\n\nRisposta - 4 Licencas Soho Restaurante Ltda01\n\nTRIBUTAÇÃO MUNICIPAL (ISSQN)\n\nTipo de Tributação do ISSQN\nOperação tributável\n\nMunicípio / Sigla UF / País de Incidência do ISSQN\nRio de Janeiro / RJ / BR\n\nRegime Especial de Tributação do ISSQN\nNenhum\n\nTipo de Imunidade do ISSQN\n-\n\nSuspensão da Exigibilidade do ISSQN\n-\n\nNúmero Processo Suspensão\n-\n\nBenefício Municipal\n-\n\nBC ISSQN\nR$ 670,00\n\nTRIBUTAÇÃO FEDERAL (EXCETO CBS)\n\nPIS - Débito Apuração Própria\nR$ 4,36\n\nTRIBUTAÇÃO IBS / CBS\n\nCálculo do BM\n-\n\nAlíquota Aplicada\n5,00 %\n\nIRRF\nR$ 10,05\n\nCOFINS - Débito Apuração Própria\nR$ 20,10\n\nTotal Deduções/Reduções\n-\n\nRetenção do ISSQN\nNão Retido\n\nContribuição Previdenciária - Retida\n-\n\nDescrição Contrib. Sociais - Retidas\nPIS/COFINS/CSLL Retidos\n\nDesconto Incondicionado\n-\n\nISSQN Apurado\nR$ 33,50\n\nContribuições Sociais - Retidas\nR$ 31,16\n\nCST / cClassTrib\n- / -\n\nIndicador de Operação / Código IBGE Incidência / Município Incidência / Sigla UF\n- / - / - / -\n\nExclusões e Reduções da Base de Cálculo\nR$ 57,96\n\nBase de Cálculo Após Exclusões e Reduções\n-\n\nRed. Alíquota IBS / Red. Alíquota CBS\n- / - / -\n\nAlíquota - IBS UF / IBS Mun\n- / -\n\nAlíq. Efetiva Municipal - IBS\n-\n\nValor Total Apurado - IBS\n-\n\nVALOR TOTAL DA NFS-E\n\nValor Apurado Municipal - IBS\n-\n\nAlíquota - CBS\n-\n\nVALOR DA OPERAÇÃO / SERVIÇO\nR$ 670,00\n\nTotal das Retenções (ISSQN / Federais)\nR$ 41,21\n\nVALOR LÍQUIDO DA NFS-e\nR$ 628,79\n\nAlíq. Efetiva Estadual - IBS\n-\n\nAlíquota Efetiva - CBS\n-\n\nDesconto Incondicionado\n-\n\nTotal do IBS/CBS\n-\n\nINFORMAÇÕES COMPLEMENTARES\nInf. Cont.: Retencoes COFINS (3,00%) R$ 20,10. CSLL (1,00%) R$ 6,70. PIS (0,65%) R$ 4,36. IRRF (1,50%) R$ 10,05.\nTotais Aproximados dos Tributos cfe. Lei nº 12.741/2012: Federais: 0,00 % ; Estaduais: 0,00 % ; Municipais: 0,00 %\n\nValor Apurado Estadual - IBS \n-\n\nValor Total Apurado - CBS \n-\n\nDesconto Condicionado\n-\n\nVALOR LÍQUIDO DA NFS-e + IBS/CBS\n-\n\nDATA CIENTIFICAÇÃO:\n\nIDENTIFICAÇÃO E ASSINATURA\n\nNº NFS-e / CHAVE NFS-e\n6041 / 33045572225308696000149000000000604126115818519833\n\nPowered by Nota Gateway\n\n\x0c'

def _extrair_6041(monkeypatch, tmp_path):
    dummy = tmp_path / "dummy_6041.pdf"
    dummy.write_bytes(b"%PDF-1.4")
    monkeypatch.setattr("src.extractors.pdf_extractor.extract_text", lambda path: TEXTO_6041)
    notas = SPPdfExtractor(str(dummy)).parse_multiple()
    assert len(notas) == 1
    return notas[0]


def _valores_conjunto(nfse):
    root = ET.fromstring(ConjuntoDadosTransformer().transform(nfse).encode('iso-8859-1'))
    el = next(e for e in root.iter() if e.tag.endswith('Valores'))
    return {c.tag.split('}')[-1]: c.text for c in el}


def test_6041_extracao_pcc_combinada(monkeypatch, tmp_path):
    nfse = _extrair_6041(monkeypatch, tmp_path)
    v = nfse.valores
    assert nfse.numero == "6041"
    assert v.valor_contribuicoes_sociais_retidas == pytest.approx(31.16)
    assert v.valor_pis == pytest.approx(0.0)
    assert v.valor_cofins == pytest.approx(0.0)
    assert v.valor_csll == pytest.approx(0.0)


def test_6041_conjunto_pcc_vai_para_valor_csll(monkeypatch, tmp_path):
    val = _valores_conjunto(_extrair_6041(monkeypatch, tmp_path))
    assert val['ValorPis'] == "0,00"
    assert val['ValorCofins'] == "0,00"
    assert val['ValorCsll'] == "31,16"
    assert val['OutrasRetencoes'] == "0,00"
    assert val['ValorIr'] == "10,05"
    assert val['IssRetido'] == "2"
    assert val['ValorIss'] == "33,50"
    assert val['ValorLiquidoNfse'] == "628,79"
    assert val['ValorServicos'] == "670,00"


def test_6041_abrasf_inalterado_pcc_em_outras_retencoes(monkeypatch, tmp_path):
    nfse = _extrair_6041(monkeypatch, tmp_path)
    root = ET.fromstring(Abrasf201Transformer().transform(nfse).encode('utf-8'))
    tags = {e.tag.split('}')[-1]: e.text for e in root.iter()}
    assert tags['OutrasRetencoes'] == "31.16"
    assert tags['ValorCsll'] == "0.00"
    assert tags['ValorPis'] == "0.00"
    assert tags['ValorCofins'] == "0.00"


def _nfse_sintetica(**valores):
    end = Endereco(logradouro="R", numero="1", bairro="B", codigo_municipio="2927408", uf="BA", cep="40000000")
    ent = Entidade(cnpj_cpf="02077434000115", razao_social="X", endereco=end)
    from datetime import datetime
    base = dict(valor_servicos=1000.0, base_calculo=1000.0, aliquota=0.05, valor_liquido_nfse=1000.0)
    base.update(valores)
    return Nfse(numero="1", codigo_verificacao="0", data_emissao=datetime(2026, 11, 30),
                competencia=datetime(2026, 11, 30), prestador=ent, tomador=ent,
                discriminacao="d", servico_codigo="1701", valores=Valores(**base))


def test_conjunto_pis_cofins_csll_ao_lado_da_combinada_sao_desconsiderados():
    """Decisão do usuário 2026-12-16: com PCC combinada > 0, PIS/COFINS/CSLL
    lidos ao lado são desconsiderados - ValorCsll = só a combinada (antes:
    6,50 / 30,00 / 10,00 e a combinada em OutrasRetencoes, que o Domínio não
    lê). Ver tests/test_pcc_combinada_desconsidera_pis_cofins.py."""
    val = _valores_conjunto(_nfse_sintetica(valor_pis=6.5, valor_cofins=30.0, valor_csll=10.0,
                                            valor_contribuicoes_sociais_retidas=5.0))
    assert (val['ValorPis'], val['ValorCofins'], val['ValorCsll'], val['OutrasRetencoes']) == (
        "0,00", "0,00", "5,00", "0,00")


def test_conjunto_sem_pcc_combinada_nao_muda():
    val = _valores_conjunto(_nfse_sintetica(outras_retencoes=7.0))
    assert (val['ValorCsll'], val['OutrasRetencoes']) == ("0,00", "7,00")


def test_conjunto_pcc_combinada_preserva_outras_retencoes_genericas():
    val = _valores_conjunto(_nfse_sintetica(outras_retencoes=7.0, valor_contribuicoes_sociais_retidas=46.5))
    assert (val['ValorPis'], val['ValorCofins'], val['ValorCsll'], val['OutrasRetencoes']) == (
        "0,00", "0,00", "46,50", "7,00")
