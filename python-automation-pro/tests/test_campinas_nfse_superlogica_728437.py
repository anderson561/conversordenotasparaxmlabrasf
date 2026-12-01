# -*- coding: utf-8 -*-
"""NFS-e de Campinas/SP do portal NOVO (novanfse.campinas.sp.gov.br).

Achado real 2026-12-01: `NF Superlógica.pdf`, 1 página, PDF DIGITAL (camada
de texto boa, 1423 caracteres). Cabeçalho "PREFEITURA MUNICIPAL DE
CAMPINAS" (com "DE") - nenhum padrão do `LAYOUT_CAMPINAS` antigo casava, a
página caía em `LAYOUT_GENERICO`, era descartada e a conversão terminava com
"parece ser baseado em imagem/scan ou vazio" - nenhum XML.

Fixtures = texto REAL extraído do PDF, verbatim:
- `PDFMINER_TEXT`: `pdfminer.high_level.extract_text` (o que o pipeline usa
  para detectar o layout). Os rótulos da nota são desenho, não texto, e a
  grade de tributos sai embaralhada.
- `LINHAS_TEXT`: `campinas_novanfse.texto_por_linhas` (PyMuPDF, palavras
  agrupadas por linha visual) - de onde os campos são lidos.
"""
import pytest

from src.extractors import campinas_novanfse
from src.extractors.pdf_extractor import LAYOUT_CAMPINAS, SPPdfExtractor, _ibge_resolver
from src.transformers.abrasf_transformer import Abrasf201Transformer
from src.transformers.conjunto_dados_transformer import ConjuntoDadosTransformer

PDF_REAL = r'L:\USUARIOS\ANDERSON\ARQUIVOS DESKTOP\Notas\NF Superlógica.pdf'

PDFMINER_TEXT = (
    'PREFEITURA MUNICIPAL DE CAMPINAS\nNOTA FISCAL DE SERVIÇOS ELETRÔNICA - NFSe\n\nNúmero da NFS-e\n728437\n'
    'Código de Verificação\nvT1cnWCAh\nData de Emissão\n13/10/2026\n\n04.833.541/0001-51\n'
    'Superlógica Tecnologias S.A.\nAvenida Antônio Carlos Couto de Barros, 567  - Vila Sônia (Sousas)\n'
    '13105-500\nCampinas\n\n000708488\n\n04.022.897/0001-05\nPorto Uno Agencia De Imoveis Ltda\n'
    'ALAMEDA SALVADOR, 1.057, SALA 2013 TORRE EUROPA\n41820-790\nSalvador\n\nCAMINHO DAS ARVORES\n\n'
    'Inscrição Municipal:    \nInscrição Estadual:     \n\nDescontos Licenciamento Mensal. imob016593...\n\n'
    'Taxa de Licenciamento Mensal. imob016593...\n\nCRM - Usuário Adicional. arbo9512...\n\n'
    'Arbo CRM Premium 500 (Mensal). arbo9512...\n\nSP\n\nBA\n\nR$ (58,35)\n\nR$ 425,96\n\nR$ 32,95\n\n'
    'R$ 383,27\n\n010501002 - Desenvolvimento e licenciamento de programas SPL\n\n'
    'VALOR TOTAL DO SERVIÇO R$ 783.83\n\nR$ 783.83\n\nR$ 783.83\n\n2.0000 %\n\nR$ 0.00\n\n(0.00 %)\n\n'
    'R$ 0.00\n\nR$ 0.00\n\n(0.00 %)\n\nR$ 0.00\n\n(0.00 %)\n\nR$ 0.00\n\nR$ 0.00\n\nR$ 0.00\n\n(0.00 %)\n\n'
    'R$ 0.00\n\nR$ 0.00\n\nR$ 15.68\n\n(0.00 %)\n\nR$ 0.00\n\nR$ 783.83\n\n'
    'Para consultar a autenticidade Site https://novanfse.campinas.sp.gov.br/notafiscal/paginas/portal/'
    '#/autenticidade -> Opção Verificar Autenticidade\n(cid:9)   CNPJ: 04833541000151\n'
    '(cid:9)   NFSe: 00728437\n(cid:9)   Inscrição municipal:000708488\n'
    '(cid:9)   Código de verificação:vT1cnWCAh\n\n'
    'VALOR APROXIMADO DOS TRIBUTOS R$ 0,00 (0,00%) Fonte: IBPT\n\n'
    '(cid:9)\n(cid:9)\n(cid:9)\n(cid:9)\n(cid:9)\n(cid:9)\n(cid:9)\n(cid:9)\n\x0c'
)

LINHAS_TEXT = (
    'Número da NFS-e\nPREFEITURA MUNICIPAL DE CAMPINAS 728437\nCódigo de Verificação\n'
    'NOTA FISCAL DE SERVIÇOS ELETRÔNICA - NFSe\nvT1cnWCAh\nData de Emissão\n13/10/2026\n'
    '04.833.541/0001-51 000708488\nSuperlógica Tecnologias S.A.\n'
    'Avenida Antônio Carlos Couto de Barros, 567 - Vila Sônia (Sousas)\n13105-500\nCampinas SP\n'
    '04.022.897/0001-05 Inscrição Municipal:\nPorto Uno Agencia De Imoveis Ltda Inscrição Estadual:\n'
    'ALAMEDA SALVADOR, 1.057, SALA 2013 TORRE EUROPA\n41820-790 CAMINHO DAS ARVORES\nSalvador BA\n'
    'Descontos Licenciamento Mensal. imob016593... R$ (58,35)\n'
    'Taxa de Licenciamento Mensal. imob016593... R$ 425,96\nCRM - Usuário Adicional. arbo9512... R$ 32,95\n'
    'Arbo CRM Premium 500 (Mensal). arbo9512... R$ 383,27\nVALOR TOTAL DO SERVIÇO R$ 783.83\n'
    '010501002 - Desenvolvimento e licenciamento de programas SPL\n'
    'R$ 783.83 R$ 783.83 2.0000 % R$ 0.00 R$ 15.68\n(0.00 %) (0.00 %) (0.00 %)\n'
    'R$ 0.00 R$ 0.00 R$ 0.00 R$ 0.00 R$ 0.00\n(0.00 %) (0.00 %)\n'
    'R$ 0.00 R$ 0.00 R$ 0.00 R$ 0.00 R$ 783.83\n'
    'Para consultar a autenticidade Site https://novanfse.campinas.sp.gov.br/notafiscal/paginas/portal/'
    '#/autenticidade -> Opção Verificar Autenticidade\nCNPJ: 04833541000151\nNFSe: 00728437\n'
    'Inscrição municipal:000708488\nCódigo de verificação:vT1cnWCAh\n'
    'VALOR APROXIMADO DOS TRIBUTOS R$ 0,00 (0,00%) Fonte: IBPT'
)

DISCRIMINACAO = (
    'Descontos Licenciamento Mensal. imob016593... R$ (58,35) | '
    'Taxa de Licenciamento Mensal. imob016593... R$ 425,96 | '
    'CRM - Usuário Adicional. arbo9512... R$ 32,95 | '
    'Arbo CRM Premium 500 (Mensal). arbo9512... R$ 383,27'
)


@pytest.fixture
def nfse(tmp_path, monkeypatch):
    """Caminho do pipeline: bloco de texto pdfminer da página (como em
    `parse_multiple`) + texto linha a linha do PDF (monkeypatch - sem o PDF)."""
    pdf = tmp_path / 'nf.pdf'
    pdf.write_bytes(b'%PDF-1.4')
    monkeypatch.setattr(campinas_novanfse, 'texto_por_linhas', lambda caminho, pagina: LINHAS_TEXT)
    ext = SPPdfExtractor(str(pdf))
    ext.raw_text = PDFMINER_TEXT
    ext._pagina_hint = 1
    return ext.parse()


def test_deteccao_pagina_e_documento():
    ext = SPPdfExtractor('x.pdf')
    assert ext._detect_layout_page(PDFMINER_TEXT) == LAYOUT_CAMPINAS
    ext.raw_text = PDFMINER_TEXT
    assert ext._detect_layout() == LAYOUT_CAMPINAS
    assert campinas_novanfse.eh_campinas_novanfse(PDFMINER_TEXT)
    assert campinas_novanfse.eh_campinas_novanfse(LINHAS_TEXT)


def test_campinas_isolado_nao_basta():
    # "Campinas" em endereço de prestador/tomador de outra prefeitura.
    assert not campinas_novanfse.eh_campinas_novanfse(
        'PREFEITURA MUNICIPAL DE SALVADOR\nNOTA FISCAL DE SERVIÇOS ELETRÔNICA\nRua X, Campinas SP')
    assert not campinas_novanfse.eh_campinas_novanfse(
        'PREFEITURA MUNICIPAL DE CAMPINAS\nNOTA FISCAL DE SERVIÇOS ELETRÔNICA - NFSe\nsem portal')


def test_cabecalho(nfse):
    assert nfse.numero == '728437'
    assert nfse.codigo_verificacao == 'vT1cnWCAh'
    assert nfse.data_emissao.strftime('%d/%m/%Y') == '13/10/2026'
    assert nfse.competencia.strftime('%m/%Y') == '10/2026'
    assert nfse.avisos == []


def test_prestador(nfse):
    p = nfse.prestador
    assert p.cnpj_cpf == '04833541000151'
    assert p.inscricao_municipal == '000708488'
    assert p.razao_social == 'Superlógica Tecnologias S.A.'
    e = p.endereco
    assert (e.logradouro, e.numero, e.complemento, e.bairro) == (
        'Avenida Antônio Carlos Couto de Barros', '567', None, 'Vila Sônia (Sousas)')
    assert (e.cep, e.municipio, e.uf, e.codigo_municipio) == ('13105500', 'Campinas', 'SP', '3509502')


def test_tomador(nfse):
    t = nfse.tomador
    assert t.cnpj_cpf == '04022897000105'
    assert t.inscricao_municipal is None
    assert t.razao_social == 'Porto Uno Agencia De Imoveis Ltda'
    e = t.endereco
    assert (e.logradouro, e.numero, e.complemento, e.bairro) == (
        'ALAMEDA SALVADOR', '1057', 'SALA 2013 TORRE EUROPA', 'CAMINHO DAS ARVORES')
    assert (e.cep, e.municipio, e.uf, e.codigo_municipio) == ('41820790', 'Salvador', 'BA', '2927408')


def test_servico_e_valores(nfse):
    assert nfse.discriminacao == DISCRIMINACAO
    assert nfse.servico_codigo == '0105'
    v = nfse.valores
    assert v.valor_servicos == 783.83
    assert v.base_calculo == 783.83
    assert v.aliquota == pytest.approx(0.02)
    assert v.valor_iss == 15.68
    assert v.iss_retido is False and v.valor_iss_retido == 0.0
    for campo in ('valor_pis', 'valor_cofins', 'valor_inss', 'valor_ir', 'valor_csll',
                  'outras_retencoes', 'valor_deducoes', 'desconto_incondicionado', 'desconto_condicionado'):
        assert getattr(v, campo) == 0.0, campo
    assert v.valor_liquido_nfse == 783.83


def test_xml_abrasf(nfse):
    xml = Abrasf201Transformer().transform(nfse)
    for trecho in ('<Numero>728437</Numero>', '<CodigoVerificacao>vT1cnWCAh</CodigoVerificacao>',
                   '<Competencia>2026-10-01</Competencia>',
                   '<ValorServicos>783.83</ValorServicos>', '<BaseCalculo>783.83</BaseCalculo>',
                   '<Aliquota>0.02</Aliquota>', '<ValorIss>15.68</ValorIss>', '<IssRetido>2</IssRetido>',
                   '<ValorLiquidoNfse>783.83</ValorLiquidoNfse>',
                   '<ItemListaServico>0105</ItemListaServico>',
                   '<CodigoTributacaoMunicipio>0105</CodigoTributacaoMunicipio>',
                   '<Cnpj>04833541000151</Cnpj>', '<Cnpj>04022897000105</Cnpj>',
                   '<CodigoMunicipio>3509502</CodigoMunicipio>', '<CodigoMunicipio>2927408</CodigoMunicipio>',
                   f'<Discriminacao>{DISCRIMINACAO}</Discriminacao>'):
        assert trecho in xml, trecho


def test_xml_conjunto(nfse):
    xml = ConjuntoDadosTransformer().transform(nfse)
    for trecho in ('<Numero>728437</Numero>', '<ValorServicos>783,83</ValorServicos>',
                   '<ValorIss>15,68</ValorIss>', '<Aliquota>0,02</Aliquota>', '<IssRetido>2</IssRetido>',
                   '<ValorLiquidoNfse>783,83</ValorLiquidoNfse>', '<Complemento>SALA 2013 TORRE EUROPA</Complemento>'):
        assert trecho in xml, trecho


def test_sem_texto_por_linhas_nao_fabrica_tributos(tmp_path, monkeypatch):
    """Sem o texto linha a linha (ex.: falha do PyMuPDF), a grade do pdfminer
    não tem ordem confiável: tributos 0,00 + aviso, nunca deslocados."""
    def falha(caminho, pagina):
        raise RuntimeError('sem PyMuPDF')
    monkeypatch.setattr(campinas_novanfse, 'texto_por_linhas', falha)
    pdf = tmp_path / 'nf.pdf'
    pdf.write_bytes(b'%PDF-1.4')
    ext = SPPdfExtractor(str(pdf))
    ext.raw_text = PDFMINER_TEXT
    ext._pagina_hint = 1
    n = ext.parse()
    assert n.numero == '728437'
    assert n.valores.valor_servicos == 783.83
    assert n.valores.valor_iss == 0.0 and n.valores.aliquota == 0.0
    assert any('Grade de tributos' in a for a in n.avisos)


def test_grade_com_celula_faltando_vira_aviso():
    texto = LINHAS_TEXT.replace('R$ 783.83 R$ 783.83 2.0000 % R$ 0.00 R$ 15.68',
                                'R$ 783.83 R$ 783.83 2.0000 % R$ 15.68')
    nota = campinas_novanfse.extrair(texto, _ibge_resolver, lambda d: True)
    assert nota.valores.valor_iss == 0.0
    assert any('Grade de tributos' in a for a in nota.avisos)


@pytest.mark.skipif(not __import__('os').path.exists(PDF_REAL), reason='PDF real indisponível')
def test_pdf_real_ponta_a_ponta():
    notas = SPPdfExtractor(PDF_REAL).parse_multiple()
    assert len(notas) == 1
    n = notas[0]
    assert (n.numero, n.valores.valor_servicos, n.valores.valor_iss) == ('728437', 783.83, 15.68)
    assert n.discriminacao == DISCRIMINACAO
