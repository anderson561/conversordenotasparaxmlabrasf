# -*- coding: utf-8 -*-
"""Saída "Conjunto de Dados" do Domínio (leiaute 129 do Importador) para NFS-e.

O conjunto do usuário ("conjunto tomadores v3.xml", Domínio > Utilitários >
Importação > Importador > Conjunto de dados) lê o XML da NFS-e de Salvador
(ABRASF 1.0: ConsultarNfseResposta/ListaNfse/CompNfse/Nfse/InfNfse, `Servico`
direto sob `InfNfse`). Os testes conferem a estrutura gerada contra a lista
de registros/campos do leiaute 129 - cópia mínima embutida abaixo + o próprio
arquivo do usuário quando presente (skip se não existir) - e os formatos
(vírgula decimal, ISO-8859-1, alíquota em fração, máscara de CNPJ/CPF).
Também garante que a saída ABRASF (formato padrão) não mudou.
"""
import os
import re
import xml.etree.ElementTree as ET
from datetime import datetime

import pytest

import src.main as main
from src.main import _pick_transformer, run_batch_conversion, run_conversion
from src.models.cte_os_model import CteOS
from src.models.nfe_produto_models import NfeProduto
from src.models.nfse_models import Endereco, Entidade, Nfse, Valores
from src.transformers.abrasf_transformer import Abrasf201Transformer
from src.transformers.conjunto_dados_transformer import ConjuntoDadosTransformer, nome_xml_conjunto
from src.transformers.cte_transformer import CteTransformer
from src.transformers.nfe_produto_transformer import NfeProdutoTransformer

ARQUIVO_CONJUNTO = r"C:\Users\ANDERSON\Desktop\conjunto tomadores v3.xml"

# Cópia mínima do leiaute 129 (ramo da NFS-e; sem Signature/Cancelamento/
# Substituição, que o conversor nunca gera): (codi_registro, tag do registro
# = campo de identificação "I", registro pai, campos "C" do registro).
LEIAUTE_129 = [
    ('38', 'CompNfse', None, ()),
    ('39', 'Nfse', '38', ()),
    ('40', 'InfNfse', '39', (
        'Numero', 'CodigoVerificacao', 'DataEmissao', 'DataEmissaoRps', 'NaturezaOperacao',
        'RegimeEspecialTributacao', 'OptanteSimplesNacional', 'IncentivadorCultural', 'Competencia',
        'NfseSubstituida', 'OutrasInformacoes', 'ValorCredito')),
    ('41', 'IdentificacaoRps', '40', ('Numero', 'Serie', 'Tipo')),
    ('42', 'Servico', '40', (
        'ItemListaServico', 'CodigoCnae', 'CodigoTributacaoMunicipio', 'Discriminacao', 'CodigoMunicipio')),
    ('43', 'Valores', '42', (
        'ValorServicos', 'ValorDeducoes', 'ValorPis', 'ValorCofins', 'ValorInss', 'ValorIr', 'ValorCsll',
        'IssRetido', 'ValorIss', 'ValorIssRetido', 'OutrasRetencoes', 'BaseCalculo', 'Aliquota',
        'ValorLiquidoNfse', 'DescontoIncondicionado', 'DescontoCondicionado')),
    ('44', 'PrestadorServico', '40', ('RazaoSocial', 'NomeFantasia')),
    ('45', 'IdentificacaoPrestador', '44', ('Cnpj', 'InscricaoMunicipal', 'Cpf')),
    ('46', 'Endereco', '44', ('Numero', 'Complemento', 'Bairro', 'CodigoMunicipio', 'Uf', 'Cep')),
    ('47', 'Contato', '44', ('Telefone', 'Email')),
    ('48', 'TomadorServico', '40', ('RazaoSocial', 'NomeFantasia')),
    ('49', 'IdentificacaoTomador', '48', ('InscricaoMunicipal',)),
    ('69', 'CpfCnpj', '49', ('CNPJ', 'CPF')),
    ('70', 'Endereco', '48', ('Numero', 'Bairro', 'CEP', 'Complemento', 'Uf', 'CodigoMunicipio', 'Endereco')),
    ('71', 'Contato', '48', ('Telefone', 'Email')),
    ('50', 'IntermediarioServico', '40', ('RazaoSocial', 'InscricaoMunicipal')),
    ('51', 'CpfCnpj', '50', ('Cpf', 'Cnpj')),
    ('52', 'OrgaoGerador', '40', ('CodigoMunicipio', 'Uf')),
    ('53', 'ContrucaoCivil', '40', ('CodigoObra', 'Art')),
]
REGISTROS_NFSE = {r[0] for r in LEIAUTE_129}

# Única tag gerada que o leiaute 129 não registra: o logradouro do PRESTADOR
# (`PrestadorServico/Endereco/Endereco`). Presente no XML real de Salvador que
# o conjunto já importa (e registrado no leiaute 171, o outro conjunto); o
# 129 só não o consome - o importador ignora tag não mapeada.
EXTRAS_FORA_DO_LEIAUTE = {('PrestadorServico', 'Endereco', 'Endereco')}

# Campos do leiaute que o conjunto CONSOME (def_tab_col / calculado /
# def_ident / manipulação / regra) - (codi_registro, nome do campo).
# `Cpf` x `Cnpj` do prestador é alternativa (regra "Inscrição"); o
# `DataHoraCancelamento` só existe em nota cancelada (fora do escopo).
CONSUMIDOS_129 = {
    ('40', 'Numero'), ('40', 'DataEmissao'), ('40', 'Competencia'), ('40', 'CodigoVerificacao'),
    ('42', 'Discriminacao'),
    ('43', 'ValorServicos'), ('43', 'Aliquota'), ('43', 'BaseCalculo'), ('43', 'ValorIss'),
    ('43', 'IssRetido'), ('43', 'ValorIssRetido'), ('43', 'ValorIr'), ('43', 'ValorInss'),
    ('43', 'ValorPis'), ('43', 'ValorCofins'), ('43', 'ValorCsll'),
    ('44', 'RazaoSocial'),
    ('45', 'Cnpj'), ('45', 'InscricaoMunicipal'),
    ('46', 'Bairro'), ('46', 'Numero'), ('46', 'CodigoMunicipio'), ('46', 'Cep'), ('46', 'Uf'),
}


# ----------------------------------------------------------------------
# Leitura do arquivo de conjunto do usuário (declara UTF-16LE, é 8-bit)
# ----------------------------------------------------------------------
def _rows(texto, tabela):
    return [dict(re.findall(r'<([a-z_0-9]+)>(.*?)</\1>', m.group(1), re.S))
            for m in re.finditer(r'<%s_row>(.*?)</%s_row>' % (tabela, tabela), texto, re.S)]


def _ler_conjunto(caminho):
    with open(caminho, 'rb') as f:
        texto = f.read().decode('latin-1')
    regs = _rows(texto, 'dw_importador_importa_leiaute_reg')
    cpos = _rows(texto, 'dw_importador_importa_leiaute_reg_cpo')
    tag, campos = {}, {}
    for c in cpos:
        if c['ident_campo'] == 'I':
            tag[c['codi_registro']] = c['nome_campo']
        elif c['ident_campo'] == 'C':
            campos.setdefault(c['codi_registro'], []).append(c['nome_campo'])
    leiaute = [(r['codi_registro'], tag[r['codi_registro']], r['codi_registro_referente'] or None,
                tuple(campos.get(r['codi_registro'], [])))
               for r in sorted(regs, key=lambda r: int(r['ordem_registro']))]
    nome_campo = {(c['codi_registro'], c['codi_campo']): c['nome_campo'] for c in cpos}
    consumidos = set()
    for tabela in ('dw_importador_importa_def_tab_col', 'dw_importador_importa_calculado',
                   'dw_importador_importa_def_ident', 'dw_importador_importa_manipulacao_col'):
        for r in _rows(texto, tabela):
            if r.get('codi_registro') and r.get('codi_campo'):
                consumidos.add((r['codi_registro'], nome_campo[(r['codi_registro'], r['codi_campo'])]))
    for r in _rows(texto, 'dw_importador_importa_regra_cla'):
        if r.get('tipo_retorno') == 'I' and r.get('codi_campo'):
            consumidos.add((r['codi_registro'], nome_campo[(r['codi_registro'], r['codi_campo'])]))
    leiaute_row = _rows(texto, 'dw_importador_importa_leiaute')[0]
    defs = _rows(texto, 'dw_importador_importa_def')
    return leiaute, consumidos, leiaute_row, defs


@pytest.fixture(scope="module")
def conjunto_usuario():
    if not os.path.exists(ARQUIVO_CONJUNTO):
        pytest.skip("arquivo de conjunto do usuário ausente nesta máquina")
    return _ler_conjunto(ARQUIVO_CONJUNTO)


# ----------------------------------------------------------------------
# Validação estrutural contra o leiaute
# ----------------------------------------------------------------------
def _validar_contra_leiaute(comp_nfse, leiaute):
    """Percorre o XML gerado a partir de CompNfse: todo elemento tem de ser
    um registro-filho do registro corrente (mesma tag, mesmo nível) ou um
    campo dele. Devolve `(erros, {(codi_registro, campo): texto})`."""
    filhos = {}
    for cod, tag, pai, campos in leiaute:
        filhos.setdefault(pai, []).append((cod, tag, campos))
    campos_de = {cod: campos for cod, _t, _p, campos in leiaute}
    raiz = [cod for cod, tag, pai, _c in leiaute if pai is None and tag == comp_nfse.tag]
    assert raiz, "CompNfse não é registro raiz do leiaute"
    erros, valores = [], {}

    def visitar(el, cod, caminho):
        for filho in el:
            regs_filhos = [c for c, t, _cs in filhos.get(cod, []) if t == filho.tag]
            novo = caminho + (filho.tag,)
            if len(filho):
                if len(regs_filhos) != 1:
                    erros.append(f"registro não mapeado no nível certo: {'/'.join(novo)}")
                    continue
                visitar(filho, regs_filhos[0], novo)
            elif filho.tag in campos_de[cod]:
                valores[(cod, filho.tag)] = filho.text or ''
            elif regs_filhos:
                pass  # registro vazio (ex.: ContrucaoCivil sem dados)
            elif novo[-3:] in EXTRAS_FORA_DO_LEIAUTE:
                pass
            else:
                erros.append(f"campo não registrado no leiaute: {'/'.join(novo)}")
    visitar(comp_nfse, raiz[0], (comp_nfse.tag,))
    return erros, valores


# ----------------------------------------------------------------------
# Fixtures de notas
# ----------------------------------------------------------------------
def _ent(doc, nome, cep="41820-774", **kw):
    return Entidade(
        cnpj_cpf=doc, razao_social=nome, inscricao_municipal=kw.pop("im", None),
        endereco=Endereco(logradouro="Rua Frederico Simões", numero="98", complemento=kw.pop("compl", None),
                          bairro="CAMINHO DAS ÁRVORES", codigo_municipio="2927408", uf="BA", cep=cep),
        **kw,
    )


def _nota(**kw):
    valores = kw.pop("valores", None) or Valores(
        valor_servicos=62082.48, base_calculo=62082.48, aliquota=0.02, valor_iss=1241.65,
        valor_liquido_nfse=62082.48)
    return Nfse(
        numero=kw.pop("numero", "2653"), codigo_verificacao="DEMFB6BW",
        data_emissao=datetime(2024, 3, 13, 12, 21, 28), competencia=datetime(2024, 3, 1),
        prestador=kw.pop("prestador", _ent("08154181000112", "CENTRAL DO DENTE - CLINICA ODONTOLOGICA LTDA",
                                           cep="04182020", im="27553800171", compl="SALA 119",
                                           telefone="(71)3388-9292", email="centraldodente@hotmail.com")),
        tomador=kw.pop("tomador", _ent("63554067001240", "HAPVIDA ASSISTENCIA MEDICA S.A.", im="16128500143")),
        discriminacao="prestação de serviços odontológico|processo 8202408334",
        servico_codigo=kw.pop("servico_codigo", "4.12"), codigo_cnae="8630504",
        valores=valores, **kw,
    )


def _nota_retencoes():
    return _nota(numero="714", valores=Valores(
        valor_servicos=10000.0, base_calculo=10000.0, aliquota=0.05, valor_iss=500.0, iss_retido=True,
        valor_iss_retido=500.0, valor_pis=65.0, valor_cofins=300.0, valor_csll=100.0, valor_ir=150.0,
        valor_inss=1100.0, valor_liquido_nfse=7785.0))


def _xml(nfse):
    return ConjuntoDadosTransformer().transform(nfse)


def _comp(xml_str):
    raiz = ET.fromstring(xml_str.encode('ISO-8859-1'))
    ns = '{http://www.abrasf.org.br/ABRASF/arquivos/nfse.xsd}'
    for el in raiz.iter():  # tira o namespace padrão para comparar as tags puras
        el.tag = el.tag.replace(ns, '')
    return raiz


def _texto(raiz, caminho):
    el = raiz.find(caminho)
    assert el is not None, caminho
    return el.text


# ----------------------------------------------------------------------
# Leiaute
# ----------------------------------------------------------------------
def test_copia_embutida_confere_com_arquivo_do_usuario(conjunto_usuario):
    leiaute, consumidos, leiaute_row, defs = conjunto_usuario
    assert leiaute_row['codi_leiaute'] == '129'
    assert leiaute_row['tipo_arquivo'] == 'X'
    assert leiaute_row['separador_decimal'] == ','
    assert [r for r in leiaute if r[0] in REGISTROS_NFSE] == LEIAUTE_129
    # Sensível a maiúsculas/minúsculas -> a caixa das tags importa.
    assert {d['diferenciar_maiusculo_minusculo'] for d in defs} == {'S'}
    nfse_consumidos = {c for c in consumidos if c[0] in REGISTROS_NFSE}
    assert nfse_consumidos - {('45', 'Cpf')} == CONSUMIDOS_129


@pytest.mark.parametrize("fabrica", [_nota, _nota_retencoes])
def test_estrutura_contra_leiaute_embutido(fabrica):
    erros, valores = _validar_contra_leiaute(_comp(_xml(fabrica()))[0][0], LEIAUTE_129)
    assert erros == []
    faltando = CONSUMIDOS_129 - set(valores)
    # ValorIssRetido só existe quando o ISS retido foi lido.
    if fabrica().valores.valor_iss_retido <= 0:
        faltando -= {('43', 'ValorIssRetido')}
    assert faltando == set()
    vazios = {k for k in CONSUMIDOS_129 if k in valores and not valores[k]}
    assert vazios == set()


def test_estrutura_contra_arquivo_do_usuario(conjunto_usuario):
    leiaute, consumidos, _row, _defs = conjunto_usuario
    erros, valores = _validar_contra_leiaute(_comp(_xml(_nota_retencoes()))[0][0], leiaute)
    assert erros == []
    exigidos = {c for c in consumidos if c[0] in REGISTROS_NFSE} - {('45', 'Cpf')}
    assert exigidos - set(valores) == set()


def test_raiz_e_aninhamento_como_xml_de_salvador():
    raiz = _comp(_xml(_nota()))
    assert raiz.tag == 'ConsultarNfseResposta'
    assert [el.tag for el in raiz] == ['ListaNfse']
    assert [el.tag for el in raiz[0]] == ['CompNfse']
    inf = raiz.find('ListaNfse/CompNfse/Nfse/InfNfse')
    assert [el.tag for el in inf] == [
        'Numero', 'CodigoVerificacao', 'DataEmissao', 'NaturezaOperacao', 'OptanteSimplesNacional',
        'IncentivadorCultural', 'Competencia', 'OutrasInformacoes', 'Servico', 'PrestadorServico',
        'TomadorServico', 'OrgaoGerador', 'ContrucaoCivil']
    # Sem DeclaracaoPrestacaoServico / ValoresNfse (isso é ABRASF 2.01).
    assert raiz.find('.//DeclaracaoPrestacaoServico') is None
    assert raiz.find('.//ValoresNfse') is None


# ----------------------------------------------------------------------
# Formatos
# ----------------------------------------------------------------------
def test_encoding_iso_8859_1_e_acentos():
    xml = _xml(_nota())
    assert xml.startswith("<?xml version='1.0' encoding='ISO-8859-1'?>")
    dados = xml.encode('ISO-8859-1')  # tem de caber em Latin-1
    assert 'CAMINHO DAS ÁRVORES'.encode('ISO-8859-1') in dados
    assert b'xmlns="http://www.abrasf.org.br/ABRASF/arquivos/nfse.xsd"' in dados


def test_caractere_fora_do_latin1_vira_referencia_numerica():
    n = _nota()
    n.discriminacao = "Serviço — etapa ≥ 2"
    xml = _xml(n)
    xml.encode('ISO-8859-1')
    assert '&#8212;' in xml and '&#8805;' in xml
    assert _texto(_comp(xml), './/Discriminacao') == "Serviço — etapa ≥ 2"


def test_decimais_com_virgula_aliquota_fracao_datas_offset():
    raiz = _comp(_xml(_nota()))
    v = raiz.find('.//Servico/Valores')
    assert v.find('ValorServicos').text == '62082,48'
    assert v.find('ValorIss').text == '1241,65'
    assert v.find('ValorPis').text == '0,00'
    assert v.find('Aliquota').text == '0,02'
    assert _texto(raiz, './/InfNfse/DataEmissao') == '2024-03-13T12:21:28-03:00'
    assert _texto(raiz, './/InfNfse/Competencia') == '2024-03-01T00:00:00-03:00'
    assert '.' not in ''.join(el.text for el in v)


def test_aliquota_nao_inteira_mantem_casas():
    n = _nota(valores=Valores(valor_servicos=100, base_calculo=100, aliquota=0.0378, valor_iss=3.78,
                              valor_liquido_nfse=100))
    assert _texto(_comp(_xml(n)), './/Aliquota') == '0,0378'


def test_cnpj_mascarado_e_caixa_das_tags_do_leiaute():
    raiz = _comp(_xml(_nota()))
    assert _texto(raiz, './/IdentificacaoPrestador/Cnpj') == '08.154.181/0001-12'
    assert _texto(raiz, './/IdentificacaoTomador/CpfCnpj/CNPJ') == '63.554.067/0012-40'
    assert raiz.find('.//IdentificacaoTomador/CpfCnpj/Cnpj') is None
    assert _texto(raiz, './/TomadorServico/Endereco/CEP') == '41820774'
    assert raiz.find('.//TomadorServico/Endereco/Cep') is None
    assert _texto(raiz, './/PrestadorServico/Endereco/Cep') == '04182020'


def test_cpf_prestador_e_tomador():
    n = _nota(prestador=_ent("123.456.789-09", "FULANO"), tomador=_ent("98765432100", "BELTRANO"))
    raiz = _comp(_xml(n))
    assert _texto(raiz, './/IdentificacaoPrestador/Cpf') == '123.456.789-09'
    assert _texto(raiz, './/IdentificacaoTomador/CpfCnpj/CPF') == '987.654.321-00'


def test_item_lista_servico_sem_ponto_nem_zero_a_esquerda():
    assert _texto(_comp(_xml(_nota(servico_codigo="4.12"))), './/ItemListaServico') == '412'
    assert _texto(_comp(_xml(_nota(servico_codigo="01.05"))), './/ItemListaServico') == '105'
    assert _texto(_comp(_xml(_nota(servico_codigo="0412"))), './/ItemListaServico') == '412'


# ----------------------------------------------------------------------
# ISS retido, retenções, intermediário
# ----------------------------------------------------------------------
def test_sem_retencao_sem_tag_valor_iss_retido():
    v = _comp(_xml(_nota())).find('.//Servico/Valores')
    assert v.find('IssRetido').text == '2'
    assert v.find('ValorIssRetido') is None
    assert v.find('ValorIss').text == '1241,65'


def test_retido_sem_valor_iss_retido_lido_sem_tag():
    # Decisão do usuário: ISS retido "Sim" mas sem o valor retido lido ->
    # sem tag (nada de fallback para ValorIss, nada de 0,00).
    n = _nota(valores=Valores(valor_servicos=1000, base_calculo=1000, aliquota=0.05, valor_iss=50,
                              iss_retido=True, valor_liquido_nfse=950))
    v = _comp(_xml(n)).find('.//Servico/Valores')
    assert v.find('IssRetido').text == '1'
    assert v.find('ValorIssRetido') is None
    assert v.find('ValorIss').text == '50,00'


def test_nota_com_retencoes():
    v = _comp(_xml(_nota_retencoes())).find('.//Servico/Valores')
    assert v.find('IssRetido').text == '1'
    assert v.find('ValorIssRetido').text == '500,00'
    assert v.find('ValorIss').text == '500,00'
    assert [v.find(t).text for t in ('ValorPis', 'ValorCofins', 'ValorCsll', 'ValorIr', 'ValorInss')] == [
        '65,00', '300,00', '100,00', '150,00', '1100,00']
    assert v.find('ValorLiquidoNfse').text == '7785,00'


def test_contribuicoes_sociais_combinadas_vao_para_valor_csll_no_conjunto():
    """Desde 2026-12-04 (NFS-e nº 6041): no Conjunto de Dados a PCC combinada,
    sem PIS/COFINS/CSLL abertos, vai para `ValorCsll` (o conjunto 111 nunca lê
    `OutrasRetencoes`); a saída ABRASF continua somando em `OutrasRetencoes`."""
    n = _nota(valores=Valores(valor_servicos=1000, base_calculo=1000, aliquota=0.02, valor_iss=20,
                              valor_contribuicoes_sociais_retidas=46.5, valor_liquido_nfse=953.5))
    raiz = _comp(_xml(n))
    assert _texto(raiz, './/ValorCsll') == '46,50'
    assert _texto(raiz, './/OutrasRetencoes') == '0,00'


def test_sem_intermediario_nao_gera_tag():
    assert _comp(_xml(_nota())).find('.//IntermediarioServico') is None


def test_com_intermediario():
    n = _nota(intermediario=_ent("11222333000181", "INTERMEDIARIA LTDA", im="999"))
    raiz = _comp(_xml(n))
    inter = raiz.find('.//InfNfse/IntermediarioServico')
    assert inter.find('RazaoSocial').text == 'INTERMEDIARIA LTDA'
    assert inter.find('CpfCnpj/Cnpj').text == '11.222.333/0001-81'
    assert inter.find('InscricaoMunicipal').text == '999'
    erros, _ = _validar_contra_leiaute(raiz[0][0], LEIAUTE_129)
    assert erros == []


def test_simples_nacional_e_sem_contato():
    n = _nota(optante_simples_nacional=True, tomador=_ent("63554067001240", "HAPVIDA"))
    raiz = _comp(_xml(n))
    assert _texto(raiz, './/OptanteSimplesNacional') == '1'
    assert _texto(raiz, './/RegimeEspecialTributacao') == '6'
    assert raiz.find('.//TomadorServico/Contato') is None


# ----------------------------------------------------------------------
# Pipeline: roteamento, nomes, encoding e ABRASF inalterado
# ----------------------------------------------------------------------
def test_pick_transformer_roteia_so_nfse():
    nfse = _nota()
    assert isinstance(_pick_transformer(nfse, "abrasf"), Abrasf201Transformer)
    assert isinstance(_pick_transformer(nfse, "abrasf", "abrasf"), Abrasf201Transformer)
    assert isinstance(_pick_transformer(nfse, "abrasf", "conjunto"), ConjuntoDadosTransformer)
    assert isinstance(_pick_transformer(NfeProduto.model_construct(), "abrasf", "conjunto"), NfeProdutoTransformer)
    assert isinstance(_pick_transformer(CteOS.model_construct(), "abrasf", "conjunto"), CteTransformer)
    assert not isinstance(_pick_transformer(nfse, "nfe", "conjunto"), ConjuntoDadosTransformer)


def test_nome_xml_conjunto():
    assert nome_xml_conjunto("x_Pagina_1_NF_12.xml") == "x_Pagina_1_NF_12_conjunto.xml"


def _fake_parse(monkeypatch, notas):
    monkeypatch.setattr(main.SPPdfExtractor, "parse_multiple", lambda self: list(notas))


def _pdf(tmp_path, nome="nota.pdf"):
    p = tmp_path / nome
    p.write_bytes(b"%PDF-1.4 dummy")
    return str(p)


def test_run_conversion_padrao_abrasf_byte_identico(monkeypatch, tmp_path):
    n = _nota()
    n.pagina_origem = 1
    _fake_parse(monkeypatch, [n])
    out = tmp_path / "out"
    run_conversion(_pdf(tmp_path), str(out / "nota.xml"))
    gerado = (out / "nota_Pagina_1_NF_2653.xml").read_bytes()
    # Exatamente o que o pipeline gravava antes: texto UTF-8 do ABRASF em modo texto.
    esperado = tmp_path / "esperado.xml"
    with open(esperado, "w", encoding="utf-8") as f:
        f.write(Abrasf201Transformer().transform(n))
    assert gerado == esperado.read_bytes()
    assert os.listdir(out) == ["nota_Pagina_1_NF_2653.xml"]


def test_run_conversion_conjunto_grava_iso_com_sufixo(monkeypatch, tmp_path):
    n = _nota()
    n.pagina_origem = 1
    _fake_parse(monkeypatch, [n])
    out = tmp_path / "out"
    run_conversion(_pdf(tmp_path), str(out / "nota.xml"), nfse_format="conjunto")
    assert os.listdir(out) == ["nota_Pagina_1_NF_2653_conjunto.xml"]
    dados = (out / "nota_Pagina_1_NF_2653_conjunto.xml").read_bytes()
    assert dados.startswith(b"<?xml version='1.0' encoding='ISO-8859-1'?>")
    assert 'ÁRVORES'.encode('ISO-8859-1') in dados
    assert _comp(dados.decode('ISO-8859-1')).find('.//IssRetido').text == '2'


def test_run_batch_conjunto_nfse_e_abrasf_padrao(monkeypatch, tmp_path):
    n = _nota()
    n.pagina_origem = 2
    _fake_parse(monkeypatch, [n])
    entrada = tmp_path / "in"
    entrada.mkdir()
    _pdf(entrada, "lote.pdf")
    run_batch_conversion(str(entrada), str(tmp_path / "abrasf"))
    run_batch_conversion(str(entrada), str(tmp_path / "conj"), nfse_format="conjunto")
    assert os.listdir(tmp_path / "abrasf") == ["lote_Pagina_2_NF_2653.xml"]
    assert os.listdir(tmp_path / "conj") == ["lote_Pagina_2_NF_2653_conjunto.xml"]


def test_formato_nfse_invalido(tmp_path):
    with pytest.raises(ValueError, match="Formato de NFS-e inválido"):
        run_conversion(_pdf(tmp_path), str(tmp_path / "x.xml"), nfse_format="xyz")
