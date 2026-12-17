# -*- coding: utf-8 -*-
r"""Nota Salvador nº 00001884 (NESTOR TAVORA ADVOGADOS ASSOCIADOS -> SINDICATO
DOS DELEGADOS DE POLÍCIA DO ESTADO DA BAHIA, R$ 11.000,00, escaneada).

Grade: Valor INSS 0,00 | Valor PIS 71,50 | Valor COFINS 330,00 | Valor IR
165,00 | Contribuições Sociais (R$) 511,50 | Outras Retenções 0,00 | Valor
Líquido 10.323,50; OUTRAS INFORMAÇÕES: "Os valores de PIS/COFINS referem-se
aos Valores de Apuração Própria". Líquido = 11.000 - 165 - 511,50: PIS/COFINS
não são retenção. Decisão do usuário 2026-12-16: a combinada (Contribuições
Sociais) é o único PCC - PIS/COFINS desconsiderados nas duas saídas. Antes:
Conjunto ValorPis 71,50 / ValorCofins 330,00 / ValorCsll 511,50.

Texto REAL do OCR da página (com o recorte dedicado da Base de Cálculo).
"""
import re
import xml.etree.ElementTree as ET
from datetime import datetime

import pytest

from src.extractors.pdf_extractor import LAYOUT_SALVADOR, SPPdfExtractor
from src.models.nfse_models import Endereco, Entidade, Nfse
from src.transformers.abrasf_transformer import Abrasf201Transformer
from src.transformers.conjunto_dados_transformer import ConjuntoDadosTransformer

OCR_1884 = 'BASE_CALCULO_RECUPERADA: 11.000,00\nNúmero da Nota:\n00001884\n\nNúmero da Nota:\nJOR 00001884\n\nData e Hora de Emissão:\n\n03/11/2026 14:56:10\nR Código de Verificação:\nalvador 9SDQ-PF1I\n\nNúmero da Nota:\nPREFEITURA MUNICIPAL DO SALVADOR 00001884\nE SECRETARIA MUNICIPAL DA FAZENDA Data e Hora de Emissão:\n03/11/2026 14:56:10\nA Código de Verificação:\nNOTA FISCAL DE SERVIÇOS ELETRÔNICA - Nota Salvador SSDAPFII ç\nPRESTADOR DE SERVIÇOS\nCPF/CNPJ Inscrição Municipal\n30.640.588/0001-09 00.643.262/001-81\nNome/Razão Social\nNESTOR TAVORA ADVOGADOS ASSOCIADOS\nEndereço o\nRua Sol Nascente 000043, EDIF CENTRO MEDICO EMPR VITRAU - FEDERAÇÃO - Salvador - CEP: 40210-760 - BA\nE-mail\navenida. bhéDterra. com.br\nTOMADOR DE SERVIÇOS / ADQUIRENTE\nNome/Razão Social o\nSINDICATO DOS DELEGADOS DE POLÍCIA DO ESTADO DA BAHIA\nCPF/CNPJ Inscrição Municipal\n07.339.369/6000-13 ==\nEndereço\nR Direita da Piedade 01 Barris - Salvador - CEP: 40070-190/BA\nE-mail\nDISCRIMINAÇÃO DOS SERVIÇOS\nServiços Advocatícios\nVencimento: Contra Apresentação\nLEI 12.741/12: ALÍQUOTA APROX. TRIBUTOS 13,45% FEDERAL E 3,00% MUNICIPAL.\nFONTE: IBPT/empresometro.com.br\nVALOR TOTAL DA NOTA = R$11.000,00\nCNAE:\nltem da Lista de Serviços:\n01714 - Advocacia.\nValor Total das Deduções (R$) Base de Cálculo (R$) Alíquota (%) Valor do ISS (R$) Crédito Nota Salvador (R$)\n0,00 11.000,00 5,00% 550,00 0,00\nValor INSS (R$) Valor PIS (R$) Valor COFINS (R$) Valor IR (R$) conti Sociais | outras Retenções (R$)] Valor Líquido (R$)\n0,00 71,50 330,00 165,00 511,50 0,00 10.323,50\n[DD [WWW WWW TDT ]UI]L]LJZW]Z]WZqW$WYW]WODWjLDjW]ZY] PP Ê,\nOUTRAS INFORMAÇÕES\n- Esta Nota Salvador foi emitida com respaldo na Lei 7.186/2006\n- Esta Nota Salvador não gera crédito pois o tomador não possui inscrição municipal em Salvador.\n- Data de vencimento do ISS desta Nota Salvador: 07/12/2026\n- COMPETÊNCIA: 11/2026 (mês/ano)\n- Código de Tributação do Município: 1714-0/01 - Advocacia\n- Os valores de PIS/COFINS referem-se aos Valores de Apuração Própria, conforme Nota Técnica nº 07 do IBS/CBS\n'


def _valores(tmp_path, texto=OCR_1884):
    dummy = tmp_path / "dummy_ssa_1884.pdf"
    dummy.write_bytes(b"%PDF-1.4")
    ext = SPPdfExtractor(str(dummy))
    ext.raw_text = texto
    ext.layout = LAYOUT_SALVADOR
    ext.from_ocr = True
    return ext._extrair_valores()


def _nfse(valores):
    end = Endereco(logradouro="R", numero="1", bairro="B", codigo_municipio="2927408", uf="BA", cep="40000000")
    ent = Entidade(cnpj_cpf="07339369600013", razao_social="X", endereco=end)
    return Nfse(numero="00001884", codigo_verificacao="9SDQ-PF1I", data_emissao=datetime(2026, 11, 3),
                competencia=datetime(2026, 11, 1), prestador=ent, tomador=ent,
                discriminacao="d", servico_codigo="1714", valores=valores)


def test_1884_extracao_pis_cofins_desconsiderados(tmp_path):
    v = _valores(tmp_path)
    assert (v.valor_pis, v.valor_cofins) == (0.0, 0.0)
    assert v.valor_csll == pytest.approx(511.50)
    assert v.valor_ir == pytest.approx(165.00)
    assert v.valor_servicos == pytest.approx(11000.00)
    assert v.valor_liquido_nfse == pytest.approx(10323.50)


def test_1884_conjunto(tmp_path):
    root = ET.fromstring(ConjuntoDadosTransformer().transform(_nfse(_valores(tmp_path))).encode('iso-8859-1'))
    el = next(e for e in root.iter() if e.tag.endswith('Valores'))
    v = {c.tag.split('}')[-1]: c.text for c in el}
    assert (v['ValorPis'], v['ValorCofins'], v['ValorCsll'], v['ValorIr'], v['OutrasRetencoes'],
            v['ValorLiquidoNfse']) == ("0,00", "0,00", "511,50", "165,00", "0,00", "10323,50")


def test_1884_abrasf(tmp_path):
    root = ET.fromstring(Abrasf201Transformer().transform(_nfse(_valores(tmp_path))).encode('utf-8'))
    blocos = []
    for el in root.iter():
        if el.tag.split('}')[-1] in ('ValoresNfse', 'Valores'):
            v = {c.tag.split('}')[-1]: c.text for c in el}
            blocos.append((v['ValorPis'], v['ValorCofins'], v['ValorCsll'], v['ValorIr'], v['OutrasRetencoes']))
    assert blocos == [("0.00", "0.00", "511.50", "165.00", "0.00")] * 2


def test_pis_cofins_retidos_de_verdade_nao_sao_zerados(tmp_path):
    """Mesma grade, mas o líquido impresso desconta PIS/COFINS (11.000 - 71,50
    - 330,00 - 165,00 - 511,50 = 9.922,00): são retenção de verdade - ficam."""
    texto = OCR_1884.replace("511,50 0,00 10.323,50", "511,50 0,00 9.922,00")
    v = _valores(tmp_path, texto)
    assert (v.valor_pis, v.valor_cofins, v.valor_csll) == (71.50, 330.00, 511.50)


def test_sem_rotulo_sociais_nem_apuracao_propria_nao_muda(tmp_path):
    """Grade antiga ("CSLL") sem a frase de apuração própria: inalterada."""
    texto = re.sub(r'conti Sociais', 'Valor CSLL (R$)', OCR_1884)
    texto = re.sub(r'- Os valores de PIS/COFINS referem-se[^\n]*', '', texto)
    v = _valores(tmp_path, texto)
    assert (v.valor_pis, v.valor_cofins, v.valor_csll) == (71.50, 330.00, 511.50)


def test_liquido_com_iss_retido_tambem_desconsidera_pis_cofins(tmp_path):
    """Mesma grade com o ISS (550,00) retido: líquido impresso 11.000 - 165 -
    511,50 - 550 = 9.773,50. Antes a conferência ignorava o ISS retido e a
    nota ficava de fora (PIS/COFINS emitidos em paralelo)."""
    texto = OCR_1884.replace("511,50 0,00 10.323,50", "511,50 0,00 9.773,50")
    v = _valores(tmp_path, texto)
    assert (v.valor_pis, v.valor_cofins, v.valor_csll) == (0.0, 0.0, 511.50)


def test_iss_retido_e_pis_cofins_retidos_de_verdade_nao_sao_zerados(tmp_path):
    """Líquido que só fecha descontando ISS E PIS/COFINS (11.000 - 165 -
    511,50 - 550 - 71,50 - 330 = 9.372,00): PIS/COFINS ficam."""
    texto = OCR_1884.replace("511,50 0,00 10.323,50", "511,50 0,00 9.372,00")
    v = _valores(tmp_path, texto)
    assert (v.valor_pis, v.valor_cofins, v.valor_csll) == (71.50, 330.00, 511.50)
