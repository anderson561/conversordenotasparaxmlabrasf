# -*- coding: utf-8 -*-
r"""Retenções na fonte (2026-12-17): ISS retido / INSS / Contribuições Sociais
extraídos como impressos - casos achados na auditoria do corpus (serviço -
retenções = líquido impresso). Texto REAL de cada página (PDF digital).

1. NFS-e nº 197851 (DANFSe v2.0, STARIAN SISTEMAS, Florianópolis/SC -> SAO
   PEDRO CONSTRUTORA, R$ 2.031,73): "Contribuições Sociais – Retidas" com
   TRAVESSÃO ("–") R$ 20,32 ("PIS/COFINS NÃO RETIDOS, CSLL RETIDO") era
   perdida - o rótulo só aceitava hífen. Líquido impresso 1.980,93 = 2.031,73
   - IRRF 30,48 - 20,32.
2. NFTS nº 20233636 (Lauro de Freitas/BA, CONSTRUNEPO PINTURAS -> SAO PEDRO
   CONSTRUTORA, R$ 19.644,38): Deduções e Base de Cálculo em branco, "5,00
   982,22 Sim" - a grade retalhava os dois números (Deduções 5,00, Base
   982,00, Alíquota 0,02%, ISS retido 2,00). Impresso: Alíquota 5,00%, ISS
   982,22 retido, líquido 18.662,16. E o layout nunca preenchia
   `valor_iss_retido` (Conjunto sem ValorIssRetido -> o conjunto 111 do
   Domínio não lança o ISS retido).
3. NFS-e nº 25 (Barreiras/BA): INSS retido 1.208,02 perdido.
4. NFS-e nº 00009474 (São Paulo/SP digital): grade "Contribuição
   Previdenciária - Retida" lida fora de ordem (IRRF e combinada perdidos).
5. Plataforma Qive (SKYTEF / CAIXA CARTÕES): "ISS Retido 1 - Sim" sem
   `valor_iss_retido`.
Detalhes junto de cada texto/teste.
"""
import xml.etree.ElementTree as ET
from datetime import datetime

import pytest

from src.extractors.pdf_extractor import (LAYOUT_LAURO_FREITAS, LAYOUT_NACIONAL_REFORMA,
                                          SPPdfExtractor)
from src.models.nfse_models import Endereco, Entidade, Nfse
from src.transformers.abrasf_transformer import Abrasf201Transformer
from src.transformers.conjunto_dados_transformer import ConjuntoDadosTransformer

TXT_197851 = 'DANFSe v2.0\nDocumento Auxiliar da NFS-e\n\nMunicípio / UF: Florianópolis / SC \nAmbiente Gerador: 2\nTipo de Ambiente: 1\n\nChave de Acesso da NFS-e\n420540722586900150001090000000197851261200001SNFS9\nNúmero da NFS-e\n 197851                    \nNúmero da DPS\n15994650\nEmitente da NFS-e\nPrestador\n\nPRESTADOR / FORNECEDOR\n\nCompetência da NFS-e \n15/12/2026\nSérie da DPS\n00001\nSituação da NFS-e\nNFS-e Gerada\nCNPJ / CPF / NIF\n58.690.015/0001-09  \n\nNome / Nome Empresarial\nSTARIAN SISTEMAS S/A\nEndereço\nAVENIDA LUIZ BOITEUX PIAZZA, 1302 - CACHOEIRA DO BOM JESUS\nSimples Nacional da Data da Competência\nNão Optante\nTOMADOR / ADQUIRENTE\n\nRegime de Apuração Tributária pelo SN\n-\nCNPJ / CPF / NIF\n03.051.741/0001-90  \n\nNome / Nome Empresarial\nSAO PEDRO CONSTRUTORA LTDA\nEndereço\nAV PRAIA DE PAJUSSARA, 554, QUADRA 28 LOTE 09 - VILAS DO ATLANTICO\n\nData e Hora da emissão da NFS-e\n15/12/2026 01:10:51\nData e Hora da emissão da DPS\n15/12/2026 01:10:23\nFinalidade\nNFS-e regular\nIndicador Municipal (Inscrição)\n-\n\nMunicípio / Sigla UF\nFlorianópolis / SC\nE-mail\nfinanceiro@starian.net.br\n\nA autenticidade desta NFS-e pode ser verificada\npela leitura deste código QR ou pela consulta da\nchave de acesso no portal nacional da NFS-e\n\nTelefone\n04830278000\n\nCódigo IBGE / CEP\n4205407 / 88.056-000\n\nIndicador Municipal (Inscrição)\n\nMunicípio / Sigla UF\nLauro De Freitas / BA\nE-mail\nsp@saopedroconstrutora.com.br\n\nTelefone\n7132720733\n\nCódigo IBGE / CEP\n2919207 / 42.708-720\n\nO DESTINATÁRIO É O PRÓPRIO TOMADOR/ADQUIRENTE DA OPERAÇÃO\n\nSERVIÇO PRESTADO\n\nINTERMEDIÁRIO DO SERVIÇO NÃO IDENTIFICADO NA NFS-e\n\nCódigo de Tributação Nacional / \nMunicipal\n01.05.01 / - \n\nCódigo da NBS\n1.1103.21.00\n\nLocal da Prestação / Sigla UF / País\nFlorianópolis / SC / BR\n\nLicenciamento ou cessão de direito de uso de programas de computação.\nDescrição do Serviço\nPrestação de serviços na modalidade SaaS.\n\nTRIBUTAÇÃO MUNICIPAL (ISSQN)\n\nRegime Especial de Tributação do ISSQN\nNenhum\n\nBenefício Municipal\n-\nBC ISSQN\nR$ 2.031,73\nTRIBUTAÇÃO FEDERAL (EXCETO CBS)\n\nPIS – Débito Apuração Própria\nR$ 13,21\nTRIBUTAÇÃO IBS / CBS\n\nExclusões e Reduções da Base de Cálculo\nR$ 114,79\n\nAlíq. Efetiva Municipal -IBS\n0,00%\nValor Total Apurado - IBS\nR$ 1,92\nVALOR TOTAL DA NFS-E\n\nTipo de Tributação do ISSQN\nOperação tributável  \n\nTipo de Imunidade do ISSQN\n-\nCálculo do BM\n-\nAlíquota Aplicada\n2,00\nIRRF\nR$ 30,48 \n\nCOFINS – Débito Apuração Própria\nR$ 60,95\nCST / cClassTrib\n000 / 000001\n\nBase de Cálculo Após Exclusões e \nReduções\nR$ 1.916,94\nValor Apurado Municipal – IBS\nR$ 0,00\nAlíquota CBS\n0,90%\nVALOR DA OPERAÇÃO / SERVIÇO\nR$ 2.031,73  \n\nMunicípio / Sigla UF / País de Incidência do ISSQN\nFlorianópolis / SC / BR\n\nSuspensão da Exigibilidade do ISSQN\n-\nTotal Deduções / Reduções\n-\nRetenção do ISSQN\nNão Retido\n\nNúmero Processo Suspensão\n-\nDesconto Incondicionado\n-\nISSQN Apurado\nR$ 40,63\n\nContribuição Previdenciária – Retida\n-\n\nContribuições Sociais – Retidas\nR$ 20,32\n\nDescrição Contrib. Sociais – Retidas\nPIS/COFINS NÃO RETIDOS, CSLL RETIDO\nIndicador de Operação / Código IBGE Incidência / Município Incidência / Sigla UF\n100501 / 2919207 / Lauro de Freitas / BA\n\nRed. Alíquota IBS/ Red. Alíquota CBS\n- / - / -\n\nAlíquota - IBS UF / IBS Mun\n0,10% / 0,00%\n\nAlíq. Efetiva Estadual -IBS\n0,10%\nAlíquota Efetiva-CBS\n0,90%\nDesconto Incondicionado\n-\n\nValor Apurado Estadual-IBS\nR$ 1,92\nValor Total Apurado - CBS\nR$ 17,25\nDesconto Condicionado\n-\n\nTotal das Retenções (ISSQN/ Federais)\nR$ 50,80\n\nVALOR LÍQUIDO DA NFS-e\nR$ 1.980,93\n\nTotal do IBS / CBS\nR$ 19,17\n\nVALOR LÍQUIDO DA NFS-e + IBS/CBS\nR$ 1.980,93\n\nINFORMACÕES COMPLEMENTARES \nInf. Cont.: Número de Referência / RPS: 227465 - Pagamento via Boleto Bancário DATA DE VENCIMENTO: 08/01/2027\nTotais Aproximados dos Tributos cfe. Lei nº 12.741/2012: Federais: R$ 273,27 ; Estaduais: R$ 0,00 ; Municipais: R$ 67,25\n\n'

TXT_20233636 = 'MUNICIPIO DE LAURO DE FREITAS\nSecretaria da Fazenda\n\nCoordenação Tributária\n\nNota Fiscal Eletrônica do Tomador de Serviços - NFTS\n\nNúmero da Nota\n\n20233636\n\nData e Hora de Emissão\n\n24/05/2023\n\n16:38:34\n\nCódigo de Verificação\n\nA autenticidade desta Nota Fiscal Eletrônica do Tomador de Serviços, poderá ser confirmada na página da MUNICIPIO DE LAURO DE FREITAS na\nInternet, no endereço http://www.laurodefreitas.ba.gov.br\n\n86BAD2578\n\nTOMADOR DE SERVIÇOS\n\nCPF/CNPJ:\n\n03.051.741/0001-90\n\nInscrição\n\n0000353043\n\nNome/Razão\n\nSAO PEDRO CONSTRUTORA LTDA\n\nEndereço:\n\nAVENIDA Praia De Pajussara, 554, QD. 28, LT. 09\n\nInscrição Estadual\n\n0\n\nBairro: Vilas Do Atlântico\n\nCEP:\n\n42708-720\n\nPRESTADOR DE SERVIÇOS\n\nCPF/CNPJ/CRI :\n\n18.046.262/0001-52\n\nInscrição\n\nMunicípio: LAURO DE FREITAS\n\nUF: BA\n\nEmail:\n\nInscrição Estadual:\n\nNome/Razão\n\nCONSTRUNEPO PINTURAS EIRELI - ME\n\nEndereço:\n\nAV ANTONIO CARLOS MAGALHAES, 2671, EDIF BAHIA CENTER\n\nBairro:\n\nBROTAS\n\nCEP:\n\n04028-000\n\nMunicípio: SALVADOR\n\nUF: BA\n\nEmail:\n\nDISCRIMINAÇÃO DOS SERVIÇOS\nSERVIÇOS DE PINTIRA NA OBRA CARREFOUR\n\nVALOR TOTAL DA NOTA FISCAL :  R$\n\n19.644,38\n\nCNAE\n\nITEM DA LISTA DE SERVIÇOS:\n\n( Lei Municipal 1572/2015 )\n\n07.02  - Execução, por administração, empreitada ou subempreitada, de obras de construção civil, hidráulica ou elétrica e de outras\nobras semelhantes, inclusive sondagem, perfuração de poços, escavação, drenagem e\n\nValor Total Deduções (R$)\n\nBase de Cálculo (R$)\n\nAlíquota (%)\n\nValor do ISS (R$)\n\nISSQN Retido (R$)\n\n5,00\n\n982,22\n\nSim\n\nVALOR LÍQUIDO DA NOTA FISCAL : R$\n\n18.662,16\n\nINFORMAÇÕES COMPLEMENTARES\n\nCompetência: 05/2023 - Tributado no Município de Lauro de Freitas - Responsável Recolhimento: Tomador\n\nDocumento Fiscal: Número: 230.\nOptante pelo Simples Nacional\n\nPercentual de Total da Dedução:\n\n'


def _valores(tmp_path, texto, layout):
    dummy = tmp_path / "dummy.pdf"
    dummy.write_bytes(b"%PDF-1.4")
    ext = SPPdfExtractor(str(dummy))
    ext.raw_text = texto
    ext.layout = layout
    ext.from_ocr = False
    return ext._extrair_valores()


def _nfse(valores):
    end = Endereco(logradouro="R", numero="1", bairro="B", codigo_municipio="2919207", uf="BA", cep="42708720")
    ent = Entidade(cnpj_cpf="03051741000190", razao_social="X", endereco=end)
    return Nfse(numero="1", codigo_verificacao="X", data_emissao=datetime(2026, 11, 3),
                competencia=datetime(2026, 11, 1), prestador=ent, tomador=ent,
                discriminacao="d", servico_codigo="0702", valores=valores)


def _conjunto(valores):
    root = ET.fromstring(ConjuntoDadosTransformer().transform(_nfse(valores)).encode('iso-8859-1'))
    el = next(e for e in root.iter() if e.tag.endswith('Valores'))
    return {c.tag.split('}')[-1]: c.text for c in el}


def _abrasf(valores):
    root = ET.fromstring(Abrasf201Transformer().transform(_nfse(valores)).encode('utf-8'))
    el = next(e for e in root.iter() if e.tag.split('}')[-1] == 'Valores')
    return {c.tag.split('}')[-1]: c.text for c in el}


def test_197851_contribuicoes_sociais_com_travessao(tmp_path):
    v = _valores(tmp_path, TXT_197851, LAYOUT_NACIONAL_REFORMA)
    assert v.valor_contribuicoes_sociais_retidas == pytest.approx(20.32)
    assert v.valor_ir == pytest.approx(30.48)
    assert v.valor_liquido_nfse == pytest.approx(1980.93)
    assert v.iss_retido is False
    c = _conjunto(v)
    assert (c['ValorCsll'], c['ValorIr'], c['ValorPis'], c['ValorCofins'], c['IssRetido']) == \
        ("20,32", "30,48", "0,00", "0,00", "2")
    assert _abrasf(v)['OutrasRetencoes'] == "20.32"


def test_20233636_grade_sem_deducoes_nem_base(tmp_path):
    v = _valores(tmp_path, TXT_20233636, LAYOUT_LAURO_FREITAS)
    assert v.valor_deducoes == 0.0
    assert v.aliquota == pytest.approx(0.05)
    assert v.valor_iss == pytest.approx(982.22)
    assert v.iss_retido is True
    assert v.valor_iss_retido == pytest.approx(982.22)
    assert v.base_calculo == pytest.approx(19644.38)
    assert v.valor_servicos - v.valor_iss_retido == pytest.approx(v.valor_liquido_nfse)


def test_20233636_conjunto_e_abrasf_levam_o_iss_retido(tmp_path):
    v = _valores(tmp_path, TXT_20233636, LAYOUT_LAURO_FREITAS)
    c = _conjunto(v)
    assert (c['IssRetido'], c['ValorIss'], c.get('ValorIssRetido')) == ("1", "982,22", "982,22")
    a = _abrasf(v)
    assert (a['IssRetido'], a['ValorIss'], a['ValorIssRetido']) == ("1", "982.22", "982.22")


def test_grade_completa_lauro_continua_igual(tmp_path):
    """Grade com os 5 valores impressos: lida como antes."""
    trecho = "5,00\n\n982,22\n\nSim"
    assert trecho in TXT_20233636
    texto = TXT_20233636.replace(trecho, "0,00\n\n19.644,38\n\n5,00\n\n982,22\n\nSim")
    v = _valores(tmp_path, texto, LAYOUT_LAURO_FREITAS)
    assert (v.valor_deducoes, v.base_calculo, v.aliquota, v.valor_iss, v.iss_retido) == \
        (0.0, 19644.38, 0.05, 982.22, True)



@pytest.mark.parametrize("modulo, mock", [
    ("tests.test_sao_paulo_skytef_layout", "MOCK_TEXT_SKYTEF"),
    ("tests.test_sao_paulo_caixa_cartoes_layout", "MOCK_TEXT_CAIXA_CARTOES"),
])
def test_qive_iss_retido_sim_preenche_valor_iss_retido(monkeypatch, tmp_path, modulo, mock):
    """Plataforma Qive (SKYTEF / CAIXA CARTÕES): com "ISS Retido 1 - Sim" o
    V. do ISS impresso é o retido - `valor_iss_retido` preenchido, senão o
    Conjunto sai sem ValorIssRetido e o Domínio não lança o ISS retido.
    Texto real das duas notas com a caixa trocada de "2 - Não" para "1 - Sim"."""
    import importlib
    texto = getattr(importlib.import_module(modulo), mock)
    assert "ISS Retido\n2 - Não" in texto
    texto = texto.replace("ISS Retido\n2 - Não", "ISS Retido\n1 - Sim")
    dummy = tmp_path / "dummy_qive.pdf"
    dummy.write_bytes(b"%PDF-1.4")
    monkeypatch.setattr("src.extractors.pdf_extractor.extract_text", lambda path: texto)
    v = SPPdfExtractor(str(dummy)).parse().valores
    assert v.iss_retido is True
    assert v.valor_iss_retido == pytest.approx(v.valor_iss)
    assert v.valor_iss > 0
    assert _conjunto(v)['ValorIssRetido'] == f"{v.valor_iss:.2f}".replace('.', ',')



# 3. NFS-e nº 25 (Barreiras/BA, PROJECT OBRAS -> SAO PEDRO CONSTRUTORA,
#    R$ 10.982,00, PDF digital): "DEMONSTRATIVO DOS TRIBUTOS FEDERAIS" com
#    INSS (R$) 1.208,02 - era perdido (ValorInss 0,00). Líquido impresso
#    9.773,98 = 10.982,00 - 1.208,02 (ISS "Não Retido").
TXT_BARREIRAS_25 = 'NOTA FISCAL DE SERVIÇOS ELETRÔNICA - NFSe\n\nMUNICIPIO DE BARREIRAS\n\nCodigo de Verificação para Autenticação: 36dbb5677\n\nEndereço: Barreiras, Bahia, BA, 47800-390\n\nCNPJ: 13.654.405/0001-95, E-mail: arrecadacao.tributos@barreiras.ba.gov.br\n\nData Fato Gerador\n\nExigibilidade de ISS\n\nRegime Tributário\n\nNúmero RPS\n\nSerie RPS\n\n15/05/2026\n\nExigível\n\nTributacao Normal\n\n-\n\n-\n\nTipo de Recolhimento\n\nSimples\n\nLocal de Prestação\n\nLocal de Recolhimento\n\nNão Retido\n\nNão Optante\n\n2903201 - Barreiras - BA\n\n2903201 - Barreiras - BA\n\nPRESTADOR\n\nRazão Social: PROJECT OBRAS LTDA\nNome Fantasia: PROJECT OBRAS\nEndereço: Rua Gersino Francisco de Amorim, 440, CASA - Bandeirantes\nBarreiras - BA - CEP:  47802-460\nE-mail: projectobras.barreiras@gmail.com - Fone: (77)3611-1828 - Celular: (77)99834-8222 - Site:  ........\nInscrição Estadual:  ........  - Inscrição Municipal: 000016492 -  CPF/CNPJ: 26.791.663/0001-65\n\nTOMADOR\n\nRazão Social: SAO PEDRO CONSTRUTORA LTDA\nEndereço: Rua RUA, 554, QUADRA 28, LOTE 09 - VILAS DO ATLANTICO\nLAURO DE FREITAS - BA - CEP:  42708720\nE-mail: sp@saopedroconstrutora.com.br - Fone:  - Celular:\nInscrição Estadual:  ........  - Inscrição Municipal: 353043 - CPF/CNPJ: 03.051.741/0001-90\n\nSERVIÇO NACIONAL\n\nEmitido em\n\n15/05/2026 16:17:56\n\nNº da Nota Fiscal\n\n25\n\n070201 - Execução, por administração, de obras de construção civil, hidráulica ou elétrica e de outras obras semelhantes, inclusive sondagem, perfuração de\npoços, escavação, drenagem e irrigação, terraplanagem, pavimentação, concretagem e a instalação e montagem de produtos, peças e equipamentos (exceto o\nfornecimento de mercadorias produzidas pelo prestador de serviços fora do local da prestação dos serviços, que fica sujeito ao ICMS).\n\nSERVIÇO\n07.02 - EXECUÇÃO, POR ADMINISTRAÇÃO, EMPREITADA OU SUBEMPREITADA, DE OBRAS DE CONSTRUÇÃO CIVIL, HIDRÁULICA OU ELÉTRICA E DE OUTRAS\nOBRAS SEMELHANTES, INCLUSIVE SONDAGEM, PERFURAÇÃO DE POÇOS, ESCAVAÇÃO, DRENAGEM E IRRIGAÇÃO, TERRAPLANAGEM, PAVIMENTAÇÃO,\nCONCRETAGEM E A INSTALAÇÃO E MONTAGEM DE PRODUTOS, PEÇAS E EQUIPAMENTOS (EXCETO O FORNECIMENTO DE MERCADORIAS PRODUZIDAS\nPELO PRESTADOR DE SERVIÇOS FORA DO LOCAL DA PRESTAÇÃO DOS SERVIÇOS, QUE FICA SUJEITO AO ICMS).\n\nREFORMA E ADEQUAÇÃO DOS SANITÁRIOS DE CLIENTES E FUNCIONÁRIOS - OBRA: ATACADÃO - BARREIRAS\n\nDISCRIMINAÇÃO DOS SERVIÇOS\n\nMEDIÇÃO 03\nDATA - 14/05/2026\n\n60% Material - R$ 6.589,20\n40% Mão de Obra - R$ 4.392,80\n\nOBSERVAÇÃO\n\nVALOR SERVIÇO\n\n(R$)\n\nDEDUÇÕES\n\n(R$)\n\nDESCONTO INCONDICIONAL\n\n10.982,00\n\n0,00\n\nDEMONSTRATIVO DOS TRIBUTOS FEDERAIS\n\nINSS\n\n(R$)\n\nIR\n\n(R$)\n\nCSLL\n\n(R$)\n\nCOFINS\n\n(R$)\n\nPIS\n\n(R$)\n\n(R$)\n\n0,00\n\nBASE CÁLCULO\n\n(R$)\n\nALÍQUOTA\n\n(%)\n\nISS\n\n(R$)\n\n10.982,00\n\n5.00\n\n549,10\n\nDESCONTO\nCONDICIONAL\n\n(R$)\n\nOUTRAS\nRETENÇÕES\n\n(R$)\n\nVALOR LÍQUIDO\n\n(R$)\n\n1.208,02\n\n0,00\n\n0,00\n\n0,00\n\n0,00\n\n0,00\n\n0,00\n\n9.773,98\n\nChave de acesso Ambiente de Dados Nacional: 29032011226791663000165260000000002526050004603961\n(Valor Líquido = Valor Serviço - INSS - IR - CSLL - Outras Retenções - COFINS - PIS - Descontos Diversos - ISS Retido - Desconto Incondicional)\n\nOUTRAS INFORMAÇÕES\n\nConsulte a autenticidade deste documento acessando o site https://www.barreiras.ba.gov.br/\n\n'


def test_barreiras_25_inss_retido(tmp_path):
    from src.extractors.pdf_extractor import LAYOUT_BARREIRAS
    v = _valores(tmp_path, TXT_BARREIRAS_25, LAYOUT_BARREIRAS)
    assert v.valor_inss == pytest.approx(1208.02)
    assert (v.valor_ir, v.valor_csll, v.valor_cofins, v.valor_pis, v.outras_retencoes) == (0, 0, 0, 0, 0)
    assert v.valor_liquido_nfse == pytest.approx(9773.98)
    assert v.iss_retido is False
    assert _conjunto(v)['ValorInss'] == "1208,02"
    assert _abrasf(v)['ValorInss'] == "1208.02"


def test_barreiras_25_bloco_que_nao_fecha_nao_e_usado(tmp_path):
    """Líquido que não fecha com os valores do bloco: retenções ficam 0 (nada inventado)."""
    from src.extractors.pdf_extractor import LAYOUT_BARREIRAS
    texto = TXT_BARREIRAS_25.replace("9.773,98", "9.000,00")
    assert texto != TXT_BARREIRAS_25
    v = _valores(tmp_path, texto, LAYOUT_BARREIRAS)
    assert v.valor_inss == 0.0



# 4. NFS-e nº 00009474 (São Paulo/SP DIGITAL, LPE ENGENHARIA -> SP
#    INCORPORADORA, R$ 5.000,00): grade "Contribuição Previdenciária - Retida
#    (R$) | IRRF | COFINS | PIS/PASEP | IPI" + "Contribuições Sociais - Retidas
#    (R$) 232,50 / 3 - PIS/COFINS/CSLL Retidos". O pdfminer embaralha os
#    valores; saía IRRF 0,00, "CSLL" 3,00 (o "3" da descrição) e líquido
#    4.997,00. Impresso: INSS 0,00, IRRF 75,00, combinada 232,50, líquido
#    4.692,50 (discriminação). Texto pdfminer REAL + texto REAL reconstruído
#    por coordenada (LTChar) da mesma página.
TXT_SP_9474 = 'PREFEITURA DO MUNICÍPIO DE SÃO PAULO\nSECRETARIA MUNICIPAL DA FAZENDA\n\nNOTA FISCAL ELETRÔNICA DE SERVIÇOS - NFS-e\n\n20261105u71729438000153\n\nIdentificador Nacional: 35503081271729438000153000000000947426118060401382\n\nNúmero da Nota\n\n00009474\nData e Hora de Emissão\n05/11/2026 20:09:22\nCódigo de Verificação\nLHH4-32PX\n\nPRESTADOR DE SERVIÇOS\n\nInscrição Municipal:\n\n2.187.169-8\n\n71.729.438/0001-53\n\nCPF/CNPJ:\nNome/Razão Social:\nEndereço:\nMunicípio: São Paulo\n\nLPE ENGENHARIA E CONSULTORIA LTDA.\n\nAV VEREADOR JOSE DINIZ 3300, CONJ 901 - SANTO AMARO - CEP: 04604-006\n\nUF: SP\n\nS P INCORPORADORA LTDA\n\nTOMADOR DE SERVIÇOS\n\nNome/Razão Social:\nCPF/CNPJ:\nEndereço:\nMunicípio:\n\n06.017.614/0001-62\n\nAV Professor Magalhães Neto 1450 - Pituba - CEP: 41810-012\nSalvador\n\nUF:\n\nBA\n\nE-mail:\n\nInscrição Municipal:\n\n----\n\nsp@saopedroconstrutora.com.br\n\nCPF/CNPJ:\n\n----\n\nNome/Razão Social:\n\n----\n\nINTERMEDIÁRIO DE SERVIÇOS\n\nDISCRIMINAÇÃO DE SERVIÇOS\n#LPE26979## Elaboração de projeto do piso de concreto da área interna do galpão e do administrativo, ambos em\nfundação direta, e ainda, do pavimento flexível da área externa do pátio, referente ao Galpão Logístico,\nsituado em Camaçari/BA.\n\n#Vencimento: 13/11/2026##\nRetenção Tributos CSLL/PIS/COFINS (4,65%) = R$ 232,50 + IRRF DE 1,5% = R$ 75,00\nValor Líquido R$ 4.692,50\n\nDepositar: Banco Itau - Agência 0745 - Conta Corrente 39.848-7\n\nVALOR TOTAL DO SERVIÇO = R$ 5.000,00\n\nContribuição Previdenciária - Retida (R$)\n\nIRRF (R$)\n\nCOFINS (R$)\n\nPIS/PASEP (R$)\n\nIPI (R$)\n\nContribuições Sociais - Retidas (R$)\n\n0,00\n\n75,00\n\n232,50\n\n150,00\n\n32,50\n\n0,00\n\nDescrição Contribuições Sociais - Retidas\n\n3 - PIS/COFINS/CSLL Retidos.\n\nCódigo do Serviço\n01521 - Engenharia e congêneres\n\nValor Total das Deduções (R$)\n0,00\n\nBase de Cálculo (R$)\n\nAlíquota (%)\n\nValor do ISS (R$)\n\n5.000,00\n\n5,00%\n\n250,00\n\nCrédito Programa da NFP (R$)\n0,00\n\nMunicípio de Prestação do Serviço\n-\n\nNúmero Inscrição da Obra\n-\n\nValor Aproximado dos Tributos / Fonte\n-\n\nOUTRAS INFORMAÇÕES\n(1) Esta NFS-e foi emitida com respaldo na Lei nº 14.097/2005; (2) Data de vencimento do ISS desta NFS-e: 10/12/2026; (3) Informações preenchidas\nnos campos de PIS e COFINS são referentes aos valores totais sobre a operação.;\n\nPágina 1 de 2\n\n'
TXT_SP_9474_COORD = 'Número da Nota\nPREFEITURA DO MUNICÍPIO DE SÃO PAULO\n00009474\nSECRETARIA MUNICIPAL DA FAZENDA Data e Hora de Emissão\n05/11/2026 20:09:22\nNOTA FISCAL ELETRÔNICA DE SERVIÇOS - NFS-e Código de Verificação\n20261105u71729438000153 LHH4-32PX\nIdentificador Nacional: 35503081271729438000153000000000947426118060401382\nPRESTADOR DE SERVIÇOS\nCPF/CNPJ: 71.729.438/0001-53 Inscrição Municipal: 2.187.169-8\nNome/Razão Social: LPE ENGENHARIA E CONSULTORIA LTDA.\nEndereço: AV VEREADOR JOSE DINIZ 3300, CONJ 901 - SANTO AMARO - CEP: 04604-006\nMunicípio: São Paulo UF: SP\nTOMADOR DE SERVIÇOS\nNome/Razão Social: S P INCORPORADORA LTDA\nCPF/CNPJ: 06.017.614/0001-62 Inscrição Municipal: ----\nEndereço: AV Professor Magalhães Neto 1450 - Pituba - CEP: 41810-012\nMunicípio: Salvador UF: BA E-mail: sp@saopedroconstrutora.com.br\nINTERMEDIÁRIO DE SERVIÇOS\nCPF/CNPJ: ---- Nome/Razão Social: ----\nDISCRIMINAÇÃO DE SERVIÇOS\n#LPE26979## Elaboração de projeto do piso de concreto da área interna do galpão e do administrativo, ambos em\nfundação direta, e ainda, do pavimento flexível da área externa do pátio, referente ao Galpão Logístico,\nsituado em Camaçari/BA.\n#Vencimento: 13/11/2026##\nRetenção Tributos CSLL/PIS/COFINS (4,65%) = R$ 232,50 + IRRF DE 1,5% = R$ 75,00\nValor Líquido R$ 4.692,50\nDepositar: Banco Itau - Agência 0745 - Conta Corrente 39.848-7\nVALOR TOTAL DO SERVIÇO = R$ 5.000,00\nContribuição Previdenciária - Retida (R$) IRRF (R$) COFINS (R$) PIS/PASEP (R$) IPI (R$)\n0,00 75,00 150,00 32,50 0,00\nContribuições Sociais - Retidas (R$) Descrição Contribuições Sociais - Retidas\n232,50 3 - PIS/COFINS/CSLL Retidos.\nCódigo do Serviço\n01521 - Engenharia e congêneres\nValor Total das Deduções (R$) Base de Cálculo (R$) Alíquota (%) Valor do ISS (R$) Crédito Programa da NFP (R$)\n0,00 5.000,00 5,00% 250,00 0,00\nMunicípio de Prestação do Serviço Número Inscrição da Obra Valor Aproximado dos Tributos / Fonte\n- - -\nOUTRAS INFORMAÇÕES\n(1) Esta NFS-e foi emitida com respaldo na Lei nº 14.097/2005; (2) Data de vencimento do ISS desta NFS-e: 10/12/2026; (3) Informações preenchidas\nnos campos de PIS e COFINS são referentes aos valores totais sobre a operação.;\nPágina 1 de 2'


def test_sp_digital_9474_grade_previdenciaria(tmp_path, monkeypatch):
    from src.extractors.pdf_extractor import LAYOUT_SAO_PAULO
    monkeypatch.setattr(SPPdfExtractor, '_reconstruir_texto_por_coordenadas',
                        lambda self: TXT_SP_9474_COORD)
    v = _valores(tmp_path, TXT_SP_9474, LAYOUT_SAO_PAULO)
    assert (v.valor_inss, v.valor_ir, v.valor_csll, v.valor_pis, v.valor_cofins) == \
        (0.0, 75.0, 232.5, 0.0, 0.0)
    assert v.valor_liquido_nfse == pytest.approx(4692.50)
    c = _conjunto(v)
    assert (c['ValorInss'], c['ValorIr'], c['ValorCsll'], c['ValorPis'], c['ValorCofins']) == \
        ("0,00", "75,00", "232,50", "0,00", "0,00")



# 6. NFS-e nº 2026000001150 (Feira de Santana/BA, template NFS-e Nacional
#    ESCANEADO, INFRATECH -> SINAL CONSTRUTORA, R$ 1.555,00): OUTRAS
#    INFORMAÇÕES imprime "O valor do ISSQN desta NFS-e foi retido pelo Tomador
#    do Serviço" (ISS Retido 77,75; IR 23,32; PIS/COFINS/CSLL Retido 72,31;
#    líquido 1.381,62). O OCR lê o líquido "1.881,62" em todas as leituras e a
#    coluna do ISS Retido vira lixo: a votação das grades não fecha e o
#    caminho de reserva saía "ISS não retido" calado, com o aviso FALSO
#    "retenções impressas 0,00". Texto = saída REAL do OCR do pipeline.
TXT_FEIRA_1150 = 'FEIRANAC_CHAVE: 29108001209029230000158202600000115026120417240704\nFEIRANAC_END_PREST: RUA CORREDOR DOS ARACAS, 991, Sim|44086690||\nFEIRANAC_CNPJ_PREST_SUFIXO: 049029230000158\nFEIRANAC_END_TOM: 4 EVANGELINA SIQUEIRA DIAS, 9995 - NOVA POJUCA|48120000||\nFEIRANAC_CNPJ_TOM_SUFIXO: 33811381000148\nFEIRANAC_CNAE: 7120100\nFEIRANAC_SERVICO: SERVIÇO PRESTADO |\nFEIRANAC_SERVICO: 0719 - Acompanhamento e fiscalização da execução de obras de engenharia, arquitetura e urbanismo. CNAE: 7120100.\nFEIRANAC_SERVICO: NBS: 114021500 - CST: 200 - Classificação Tributária: 200052 - Indicador de Operação: 030102,\nFEIRANAC_DESC: Prestação de Serviço: Ensaio de resistência a compressão de concreto,\nFEIRANAC_DESC: Taxa Administrativa e Emissão de Laudos.\nFEIRANAC_DESC: Período: Outubro/2026\nFEIRANAC_DESC: Forma de pagamento: Boleto\nFEIRANAC_DESC: Vencimento: 14/01/2027. cc Tc Tirao]\nFEIRANAC_DESC_CORTADO: 0\nFEIRANAC_DESCSCAN: Prestação de Serviço: Ensaio de resistência a compressão de c\nFEIRANAC_DESCSCAN_DIVERGENTE: Prestação de Serviço: Ensaio de resistência a compressão de c|Prestação de Serviço: Ensaio de resistência a compressão de concreto, / Prestação de Serviço: Ensaio de resistência a compressão de concreto.\nFEIRANAC_DESCSCAN: Taxa Administrativa e Emissão de Laudos.\nFEIRANAC_DESCSCAN: Obra : 026 CONDER\nFEIRANAC_DESCSCAN: Período: Outubro/2026\nFEIRANAC_DESCSCAN: Forma de pagamento: Boleto\nFEIRANAC_DESCSCAN: Vencimento: 14/01/2027.\nFEIRANAC_GRADE_FED: 3.0|0,00 23,32 0,00 0,00 72,31 0,00\nFEIRANAC_GRADE_VAL: 3.0|1.555,00 0,00 0,00 0,00 1.555,00 5,00 dic si TUAS\nFEIRANAC_GRADE_IBS: 3.0|1.477,25 0,10/0,90 30,00/30,00 1,03 9,31 1.881,62 1.555,00\nFEIRANAC_GRADE_FED: 3.5|0,00 PE BRA 0,00 0,00 72,31 0,00\nFEIRANAC_GRADE_VAL: 3.5|1.555,00 0,00 0,00 0,00 1.555,00 5,00 PR PE do]\nFEIRANAC_GRADE_IBS: 3.5|1.477,25 0,10/0,90 30,00/30,00 1,03 9,31 1.881,62 1.555,00\nFEIRANAC_GRADE_FED: 4.0|0,00 23,32 0,00 0,00 72,31 0,00\nFEIRANAC_GRADE_VAL: 4.0|1.555,00 0,00 0,00 0,00 1.555,00 5,00 dig a PE o]\nFEIRANAC_GRADE_IBS: 4.0|1.477,25 0,10/0,90 30,00/30,00 1,03 9,31 1.B81,62 1.555,00\n\nMUNICÍPIO DE FEIRA DE SANTANA\n\nSecretaria Municipal da Fazenda\n\nDepartarmento de Administração Tributária - Endereço: Rua Barão de Cotegipe, nº 764 -\n\nCentro - CEP 44.001-550 - Feira de Santana/BA - Telefone: (75) 3617-2500\n\nNOTA FISCAL DE SERVIÇOS ELETRÔNICA - NFS-e\n\nEmissão (Horário de Brasília) Período de Competência\n\nMunicípio de Prestação do Serviço\n\nimples Nacional\não\n\n14/12/2026 08:39:20 12/2026 Lajedinho - BA\nReg. Especial Tributação Exigibilidade do ISS\nNenhum Exigivel em Lajedinho\nPRESTADOR DE SERVIÇOS\nRazão Social\nINFRATECH SERVICOS DE ENGENHARIA LTDA\nNome Fantasia Incentivador Cultural\nNão\nCPF/CNPJ Inscrição Municipal Inscrição Estadual Fone/Fax E-mail\n09.029.230/0001-58 602345 (75) 3221-1805 financeiroQinfratech.eng.br\nEndereço\nRUA CORREDOR DOS ARACAS, 991, Sim - CEP: 44086-690 - Feira de Santana - BA\nTOMADOR DE SERVIÇOS\n\nNome/Razão Social\nSINAL CONSTRUTORA LTDA\n\nCPF/CNPJ\n33.811.381/0001-48\n\nInscrição Municipal Inscrição Estadual\n\n026764519 (71) 3535-0565\n\nEndereço\nR Z EVANGELINA SIQUEIRA DIAS, 9995 - NOVA POJUCA - CEP; 48120-000 - Pojuca - BA\n\nSERVIÇO PRESTADO\n0719 - Acompanhamento e fiscalização da execução de obras de engenharia, arquitetura e urbanismo. CNAE: 7120100.\n\nNBS: 114021500 - CST: 200 - Classificação Tributária: 200052 - Indicador de Operação: 030102.\n\nDESCRIÇÃO DOS SERVIÇOS\n\nPrestação de Serviço: Ensaio de resistência a compressão de concreto.\nTaxa Administrativa e Emissão de Laudos.\n\nObra : 026 CONDER\n\nPeríodo: Outubro/2026\n\nForma de pagamento: Boleto\n\nVencimento: 14/01/2027.\n\nFone/Fax E-mail\n\nsinalconstrutora L988Ggmail.co\n\nN VISTO 7\nTRIBUTOS FEDERAIS\nINSS (R$) IR (R$) PIS Próprio (R$) COFINS Próprio (R$) PIS/COFINS/CSLL Retido (R$) Outras Retenções (R$)\n0,00 23,32 0,00 0,00 72,31 0,00\nVALORES\nValor dos Serviços (R$) Deduções (R$) Desc, Cond. (R$) Desc. Incond. (R$) B.C. do ISS (R$) Alíquota ISS (%) ES (R$) ISS Retido (R$)\n1.555,00 0,00 0,00 0,00 1.555,00 5,00 digo PEA io)\nB.C. do IBS/CBS (R$) Alíquota IBS/CBS (%) Redução IBS/CBS (%) IBS (R$) CBS (R$) Valor Liquifio (R$) Valor Total (R$)\n1.477,25 0,10/0,90 30,00/30,00 1,03 9,31 1.881,62 1.555,00\nOUTRAS INFORMAÇÕES\n\n“b, aprox. R$ 209,15 Federal € R$ 77,75 Municipal. Fonte: IBPT [ABFBOF]\n\nvalor do ISSQN desta NFS-e foi retido pelo Tomador do Serviço. º\n\nonstrução Civil - Endereço da obra: Praça Higino de Oliveira Píínio, 40, Centro - Lajedinho - BA - CEP: 46825-000.\nhave de Acesso da NFS-e Nacional: 29108001209029230000158202600000115026120417240704\n\ntuação Tributária do PIS/COFINS Próprio: 00 - Nenhum,\n\npo de Retenção do PIS/COFINS/CSLL: 3 - PIS/COFINS/CSLL Retidos.\n\nsualizado em: 14/12/2026 08:39:20 | Para validação desta NfSe acesse: http:/ffeiradesantanaba. webiss. com. br/extemo/nfse/validar\ntê NFS-€ é autodeciaratória. Esta NFS-e foi emitida com respaldo no Decreto nº 8.471 de 20 de dezembro de 2011.\n'


def test_feira_1150_iss_retido_impresso_sem_valor_vira_sentinela(monkeypatch):
    from src.extractors import pdf_extractor as mod
    monkeypatch.setattr(mod, "extract_text", lambda path: "")
    monkeypatch.setattr(SPPdfExtractor, "_extract_via_ocr", lambda self: TXT_FEIRA_1150)
    n = SPPdfExtractor("tests/dummy_infratech_1150.pdf").parse_multiple()[0]
    v = n.valores
    assert v.iss_retido is True
    assert v.valor_ir == v.valor_contribuicoes_sociais_retidas == 0.0  # não confirmados
    avisos = " ".join(n.avisos)
    assert "ISS retido pelo Tomador" in avisos
    assert "sem leitura confirmada" in avisos
    assert "impressas 0,00" not in avisos
    c = _conjunto(v)
    assert c['IssRetido'] == "1"
