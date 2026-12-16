# -*- coding: utf-8 -*-
r"""Retenção COMBINADA de "Contribuições Sociais Retidas" (PIS/COFINS/CSLL num
valor único) é o ÚNICO valor de PCC a extrair - decisão do usuário 2026-12-16.

PIS/COFINS impressos ao lado da combinada (ex.: São Paulo "COFINS (R$) /
PIS/PASEP (R$)", Feira "PIS/COFINS Próprio") são DESCONSIDERADOS: nunca somados
ao campo de Contribuições Sociais Retidas (CSLL) e nunca emitidos em
ValorPis/ValorCofins junto com a combinada. Vale para as duas saídas:

- Conjunto de Dados: ValorPis 0, ValorCofins 0, ValorCsll = combinada (sem
  somar nada), OutrasRetencoes sem a combinada.
- ABRASF: ValorPis/ValorCofins/ValorCsll 0; a combinada continua onde já saía
  (OutrasRetencoes).

Notas com PIS/COFINS/CSLL retidos SEPARADOS e sem combinada não mudam.

Caso real: APROAR nº 00000229 (São Paulo/SP escaneada, modelo "Contribuição
Previdenciária"): "Contribuições Sociais - Retidas" R$ 1.852,05 ("3 -
PIS/COFINS/CSLL Retidos") + caixas COFINS 1.194,87 / PIS/PASEP 258,89. Saía
PIS 258,89 / COFINS 1.194,87 / CSLL 1.852,05 (dupla contagem) e líquido
35.925,75 - o impresso na discriminação é 37.379,51 (serviço - IRRF -
combinada). Texto REAL do OCR da nota (trecho de valores).
"""
import os
import xml.etree.ElementTree as ET
from datetime import datetime

import pytest

from src.extractors.pdf_extractor import LAYOUT_SAO_PAULO_2, SPPdfExtractor
from src.models.nfse_models import Endereco, Entidade, Nfse, Valores
from src.transformers.abrasf_transformer import Abrasf201Transformer
from src.transformers.conjunto_dados_transformer import ConjuntoDadosTransformer

# Trecho REAL do texto OCR (com os marcadores do recorte dedicado) da NFS-e
# APROAR nº 00000229 (Notas/122026/APROAR NF 229  07 DEZ042.pdf).
OCR_APROAR_229 = 'SP2RET_FEDERAIS: 0,00 597,44 1.194,87 258,89\nSP2RET_CSLL: 1.852,05\n\n\n| DISCRIMINAÇÃO DE SERVIÇOS\nReferente a taxa de consultoria do trimestre novembro, dezembro e janeiro de 2027.\n(=) Valor liquido: RS 37.379,51\nPIS: R$ 258,89\nCofins: R$ 1.194,87\nCSLL: R$ 398,29\nIRRF: R$ 597,44\n| VALOR TOTAL DO SERVIÇO = R$ 39.829,00\n\nContribuição Previdenciária - Retida (R$) IRRF (RS) COFINS (R$) PIS/PASEP (R$) IPI(RS)\n\n| 0,00 597,44 1.194,87 258,89 -\n\nContribuições Sociais - Retidas (R$) Descrição Contribuições Sociais - Retidas 1\n1.852,05 3 - PIS/COFINS/CSLL Retidos.\n\nÉ,\n\nERES go do Serviço\n715 - Assessoria ou consultoria de qualquer natureza, não contida em outros itens desta lista.\n\n| Valor Total das Deduções (R$) Base de Cálculo (R$) Alíquota (%) Valor do ISS (R$) Crédito Programa da NFP (R$)\n\n| 0,00 39.829,00 5,00% 1.991,45 0,00\n| Municipio de Prestação do Serviço Número Inscrição da Obra Valor Aproximado dos Tributos / Fonte\n\n| . - R$ 2.449,49\n\n|\n\nOUTRAS INFORMAÇÕES\n|(1) Esta NFS-e foi emitida com respaldo na Lei nº 14.097/2005; (2) Data de vencimento do ISS desta NFS-e: 10/01/2027; (3) Informações preenchidas\n| nos campos de PIS e COFINS são referentes aos valores totais sobre a operação.;'


def _nfse(**valores):
    end = Endereco(logradouro="R", numero="1", bairro="B", codigo_municipio="2927408", uf="BA", cep="40000000")
    ent = Entidade(cnpj_cpf="02077434000115", razao_social="X", endereco=end)
    base = dict(valor_servicos=1000.0, base_calculo=1000.0, aliquota=0.05, valor_liquido_nfse=1000.0)
    base.update(valores)
    return Nfse(numero="1", codigo_verificacao="0", data_emissao=datetime(2026, 11, 30),
                competencia=datetime(2026, 11, 30), prestador=ent, tomador=ent,
                discriminacao="d", servico_codigo="1701", valores=Valores(**base))


def _conjunto(nfse):
    root = ET.fromstring(ConjuntoDadosTransformer().transform(nfse).encode('iso-8859-1'))
    el = next(e for e in root.iter() if e.tag.endswith('Valores'))
    v = {c.tag.split('}')[-1]: c.text for c in el}
    return v['ValorPis'], v['ValorCofins'], v['ValorCsll'], v['OutrasRetencoes']


def _abrasf(nfse):
    """(Pis, Cofins, Csll, OutrasRetencoes) dos DOIS blocos de valores do
    ABRASF (ValoresNfse e Servico/Valores) - têm de ser iguais."""
    root = ET.fromstring(Abrasf201Transformer().transform(nfse).encode('utf-8'))
    blocos = []
    for el in root.iter():
        nome = el.tag.split('}')[-1]
        if nome in ('ValoresNfse', 'Valores'):
            v = {c.tag.split('}')[-1]: c.text for c in el}
            blocos.append((v['ValorPis'], v['ValorCofins'], v['ValorCsll'], v['OutrasRetencoes']))
    assert len(blocos) == 2 and blocos[0] == blocos[1]
    return blocos[0]


# --- Combinada sozinha (comportamento já existente, travado) ----------------

def test_combinada_so_conjunto():
    assert _conjunto(_nfse(valor_contribuicoes_sociais_retidas=46.5)) == ("0,00", "0,00", "46,50", "0,00")


def test_combinada_so_abrasf():
    assert _abrasf(_nfse(valor_contribuicoes_sociais_retidas=46.5)) == ("0.00", "0.00", "0.00", "46.50")


# --- Combinada + PIS/COFINS impressos: PIS/COFINS desconsiderados -----------

def test_combinada_com_pis_cofins_conjunto():
    n = _nfse(valor_pis=6.5, valor_cofins=30.0, valor_contribuicoes_sociais_retidas=46.5)
    assert _conjunto(n) == ("0,00", "0,00", "46,50", "0,00")


def test_combinada_com_pis_cofins_abrasf():
    n = _nfse(valor_pis=6.5, valor_cofins=30.0, valor_contribuicoes_sociais_retidas=46.5)
    assert _abrasf(n) == ("0.00", "0.00", "0.00", "46.50")


def test_combinada_com_pis_cofins_csll_nunca_soma():
    """CSLL ao lado da combinada também não é somada: ValorCsll = só a
    combinada no Conjunto; no ABRASF a combinada segue em OutrasRetencoes."""
    n = _nfse(valor_pis=6.5, valor_cofins=30.0, valor_csll=10.0, valor_contribuicoes_sociais_retidas=46.5)
    assert _conjunto(n) == ("0,00", "0,00", "46,50", "0,00")
    assert _abrasf(n) == ("0.00", "0.00", "0.00", "46.50")


def test_combinada_preserva_outras_retencoes_genericas():
    n = _nfse(valor_pis=6.5, valor_cofins=30.0, outras_retencoes=7.0, valor_contribuicoes_sociais_retidas=46.5)
    assert _conjunto(n) == ("0,00", "0,00", "46,50", "7,00")
    assert _abrasf(n) == ("0.00", "0.00", "0.00", "53.50")


def test_liquido_e_impresso_nao_muda():
    n = _nfse(valor_pis=6.5, valor_cofins=30.0, valor_contribuicoes_sociais_retidas=46.5,
              valor_liquido_nfse=953.5)
    root = ET.fromstring(ConjuntoDadosTransformer().transform(n).encode('iso-8859-1'))
    assert next(e for e in root.iter() if e.tag.endswith('ValorLiquidoNfse')).text == "953,50"


# --- Separados, sem combinada: inalterado (ex.: layout Raízen) -------------

def test_separados_sem_combinada_inalterado():
    n = _nfse(valor_pis=13.01, valor_cofins=60.03, valor_csll=20.01)
    assert _conjunto(n) == ("13,01", "60,03", "20,01", "0,00")
    assert _abrasf(n) == ("13.01", "60.03", "20.01", "0.00")


# --- Caso real APROAR nº 00000229 (São Paulo escaneada) ---------------------

def _valores_aproar(tmp_path):
    dummy = tmp_path / "dummy_aproar_229.pdf"
    dummy.write_bytes(b"%PDF-1.4")
    ext = SPPdfExtractor(str(dummy))
    ext.raw_text = OCR_APROAR_229
    ext.layout = LAYOUT_SAO_PAULO_2
    ext.from_ocr = True
    return ext._extrair_valores()


def test_aproar_229_extracao_pis_cofins_desconsiderados(tmp_path):
    v = _valores_aproar(tmp_path)
    assert v.valor_servicos == pytest.approx(39829.00)
    assert v.valor_ir == pytest.approx(597.44)
    # "Contribuições Sociais - Retidas" continua no campo CSLL (tag de
    # destino inalterada), sem PIS/COFINS em paralelo.
    assert v.valor_csll == pytest.approx(1852.05)
    assert v.valor_pis == 0.0 and v.valor_cofins == 0.0
    # Líquido = o impresso na discriminação ("(=) Valor liquido: R$ 37.379,51").
    assert v.valor_liquido_nfse == pytest.approx(37379.51)


def test_aproar_229_saidas(tmp_path):
    v = _valores_aproar(tmp_path)
    n = _nfse(**v.model_dump())
    assert _conjunto(n) == ("0,00", "0,00", "1852,05", "0,00")
    assert _abrasf(n) == ("0.00", "0.00", "1852.05", "0.00")
