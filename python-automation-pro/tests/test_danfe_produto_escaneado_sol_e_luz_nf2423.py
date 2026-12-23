# -*- coding: utf-8 -*-
"""DANFE (NF-e Modelo 55) ESCANEADO da SOL E LUZ COMERCIO E SERVICOS EIRELI
(CNPJ 17.974.034/0001-80, Salvador/BA) -> PH GESTAO E CONSULTORIA SA
(Camaçari/BA), NF-e real nº 2.423, série 1, R$206,76 - remessa em comodato de
3 toners (CFOP 5908, origem 7 + CST 41). Página 11 do lote
"Notas_Fiscais_emitidas_e_recebidas_11.2026_-_PH_Gestao_SEDE.pdf".

Na main a página era detectada como DANFE escaneado, mas
`_parse_danfe_produto_ocr` (escrito para o texto "rótulo e valor na mesma
linha" da nota nº 764) não reconhecia o formato "rótulo\\nvalor" deste DANFE:
emitente "Não Identificado", destinatário com CNPJ zerado, natureza "VENDA DE
MERCADORIA", item "Produto" com NCM/CFOP 0, vNF 0 e modFrete 9.

O texto abaixo é o resultado REAL de `_ocr_page` para a página 11 (Tesseract,
com os 4 recortes genéricos de DANFE prependados e os recortes da SOL E LUZ -
endereço/bairro do destinatário e 10 leituras da linha do item - anexados).
Ver `src/extractors/danfe_sol_e_luz.py`."""
import os
import xml.etree.ElementTree as ET

from src.extractors.pdf_extractor import SPPdfExtractor, LAYOUT_DANFE_PRODUTO
from src.extractors import danfe_sol_e_luz
from src.models.nfe_produto_models import NfeProduto
from src.transformers.nfe_produto_transformer import NfeProdutoTransformer

MOCK_TEXT = (
    'VI rãs RUA JORGE NOVIS, 333 SALA 2 TERREO DUNA\n'
    'E VILA LAURA DA NC\n'
    'od SALVADOR (84) ELE\n'
    'CEP: 40270-370 0 - Entr\n'
    'TELEFONE: (71) 3261-7495 1- Saíd\n'
    'Nº\n'
    'SÉRIE\n'
    'FOLH:\n'
    'NATUREZA DA OPERAÇÃO\n'
    'Remessa de bem por conta de contrato de comodato\n'
    'INSCRIÇÃO ESTADUAL INSCRIÇÃO ESTADUAL SUB, TRIF\n'
    '108434226\n'
    'DESTINATÁRIO/REMETENTE\n'
    '\n'
    '<<<DANFE_PRODUTO_RECUT>>>\n'
    'ESPN IE DF A PALA LA DAR UM FE VARAS TEME Va TST Lda tg e ia e Dad, ur aci, =.\n'
    '0.00 0,00 0,00 0,00 206,76\n'
    '\n'
    '0.00 0,00 0,00 0,00 "206,76\n'
    '\n'
    'TRANSPORTADOR/VOLUMES TRANSPORTADOS\n'
    '\n'
    'RAZÃO SOCIAL FRETE POR CONTA | CODIGO ANTT PLACA DO VEÍC ENPIVCPF\n'
    '\n'
    'Nenhum | - Dest. E\n'
    '\n'
    '= MENTCIPIO UF INSCRICÃO ESTADUAI\n'
    '\n'
    '<<<DANFE_PRODUTO_RECUT>>>\n'
    'l\n'
    'TNMTICOMEP | TONER COMP BROTHER PDCPL S002- | Rd\n'
    'Localização LE CI PA NS\n'
    '\n'
    '<<<DANFE_PRODUTO_RECUT>>>\n'
    'B. CALC | VAL!\n'
    '\n'
    '. VALOR VALOR PCA IUMS HUM\n'
    '“ST LCFOP | UNID. | QUAN\n'
    '\n'
    'ST | CFOP| UNID) QUANT | mario | TOTAL | ICMS | sunsT | sue:\n'
    '\n'
    '[RIB [RH\n'
    '\n'
    '41 15908 | UN 3 206,76 0.00 Ed (10\n'
    '\n'
    'B. CALC. | VALOR ALIQUOTAS VALOR\n'
    'CEOP | UNID. | QUANT AN IO | || A psp\n'
    'UNITÁRIO | TOTAL SUBST. | SUBST. | ICMS PL |acms | tl | TRIBUTOS\n'
    'LRIB LRIB.\n'
    '3\n'
    '\n'
    '5908 08,92 206,76\n'
    '\n'
    '\n'
    'FRETE POR CONTA | | - Dest.\n'
    '\n'
    '<<<DANFE_PRODUTO_RECUT>>>\n'
    'RECEBEMOS DE SOL E LUZ COMERCIO E SERVICOS EIRELIOS PRODUTOS/SERVIÇOS CONSTANTES NA NOTA FISCAL INDICADA AO LADO EMISSÃO: 06/11/2026\n'
    '\n'
    'DATA DE RECEBIMENTO\n'
    '\n'
    'AS\n'
    '\n'
    'NF-e\n'
    'Nº: 000.002,423\n'
    'SÉRIE: 1\n'
    '\n'
    'VILA LAURA\n'
    'SALVADOR (BA)\n'
    'BA\n'
    'CEP: 40270-370\n'
    'TELEFONE: (71) 3261-7495\n'
    '\n'
    'RUA JORGE NOVIS, 333 SALA 2 TERREO\n'
    '\n'
    'DANFE\n'
    'DOCUMENTO AUXILIAR\n'
    '\n'
    'SÉRIE: 1\n'
    'FOLHA: 1 del\n'
    '\n'
    'A\n'
    '\n'
    'mu\n'
    '\n'
    'DA NOTA FISCAL\n'
    'ELETRÔNICA CHAVE DE ACESSO\n'
    '0 - Entrada [1] 2926 11179740 3400 0180 5500 1000 0024 2310 7134 4899\n'
    '1 - Saída\n'
    'Nº\n'
    '\n'
    'Consulta de autenticidade no portal nacional da NF-e\n'
    'www nfe fazenda gov. br/portal ou no site da Sefaz. Autorizadora\n'
    '\n'
    '000.002.423\n'
    '| a\n'
    '\n'
    'NATUREZA DA OPERAÇÃO\n'
    '\n'
    'ESTADUAL\n'
    '\n'
    'Rem de bem por conta de contrato de comodato\n'
    '\n'
    'INSCRIÇÃO ESTADUAL SUB, TRIBUTARIA\n'
    '\n'
    'PROTOCOLO DE AUTORIZAÇÃO DF USO -\n'
    '129261308293034 - 06/11/2026 09:21:04\n'
    '| |\n'
    'CNPJ |\n'
    '17.974.034/0001-80\n'
    '\n'
    'DESTINATÁRIO/REMETENTE\n'
    '\n'
    'NOME RAZÃO SOCIAL\n'
    '\n'
    'PH GESTAO E CONSULTORIA SA\n'
    '\n'
    'ENDEREÇO\n'
    '\n'
    'BAIRRO DISTRITO CEP\n'
    '\n'
    'ALAMEDA HUMAITA 0 COND GUARAJUBA S PREMIUSGUARAJUBA MONTE GORDO 42840-562\n'
    '\n'
    'DATA DA EMISSÃO\n'
    '\n'
    '06/11/2026\n'
    '\n'
    'DATA DE SAÍDA/ENTRADA\n'
    '\n'
    '06/11/2026\n'
    '\n'
    'CNPJ/CPF\n'
    '25.311.856/0001-09\n'
    '\n'
    'MUNICÍPIO\n'
    '\n'
    'CAMACARI(B\n'
    '|€ M RI(BA)\n'
    '\n'
    'FATURA\n'
    'CÁLCULO DO IMPOSTO\n'
    '\n'
    'BASE DE CALCULO DE ICMS\n'
    '0.00\n'
    'VALOR DO FRETE VALOR DO SEGURO — | DESCONTO\n'
    '\n'
    '0,00 0,00 0,00\n'
    '\n'
    'VALOR DO ICMS\n'
    '\n'
    '0,00\n'
    '\n'
    '0\n'
    '\n'
    'BASE DE CÁLCULS\n'
    '\n'
    'HORA DE SAÍDA\n'
    '\n'
    '09:31:00\n'
    '\n'
    'FONE/FAX UF INSCRIÇÃO ESTADUAL\n'
    '(71) 3248-7400 BA :\n'
    '\n'
    'VALOR TOTAL DOS PRODUTOS\n'
    '\n'
    'O ICMS ST VALOR DO ICMS SUBSTITUIÇÃO\n'
    '+00 0,00 206,76\n'
    '\n'
    '0,00\n'
    '\n'
    'OUTRAS DESPESAS ACI\n'
    '\n'
    'ESSÓRIAS | VALOR DO IP VALOR APROX. DOS TRIBUTOS | VALOR TOTAL DA NOTA\n'
    '0,00 0,00 206,76\n'
    '\n'
    'TRANSPORTADOR/VOLUMES TRANSPORTADOS\n'
    '\n'
    'RAZÃO SOCIAL\n'
    'Nenhum\n'
    '\n'
    'FRETE POR CONTA\n'
    '| - Dest.\n'
    '\n'
    'CÓDIGO ANTT PLACA DO VEÍC\n'
    '\n'
    'ENDEREÇO\n'
    '\n'
    'MUNICÍPIO\n'
    '\n'
    'SALVADOR (BA)\n'
    '\n'
    'INSCRIÇÃO ESTADUAI\n'
    '\n'
    'QUANTIDADE ESPLCIE\n'
    '| CaixaPacote\n'
    'DADOS DO PRODUTO/SERVIÇO\n'
    '=\n'
    '\n'
    'MARCA\n'
    '\n'
    'NUMERAÇÃO PESO BRUTO PESO LIQUIDO\n'
    '1 140,000 0,000\n'
    '\n'
    'COD. PROD. DESCRIÇÃO DO PRODUTO SERVIÇO NOM SH\n'
    '\n'
    'TNM72COMP| TONER COMP BROTHER PDCPL 5602- | 84439933 | 7\n'
    'Localização LE CI P3 Ná\n'
    '\n'
    'crop QUANT\n'
    '\n'
    '5908\n'
    '\n'
    'VALOR\n'
    'VALOR | VALOR ICMS | VALOR\n'
    'UNITARIO | TOTAL SUBST. | ICMS\n'
    'ERIB.\n'
    '\n'
    'VALOR\n'
    'APROX. DOS\n'
    'TRIBUTOS\n'
    '\n'
    'DADOS ADICIONAIS\n'
    '\n'
    'INFORMAÇÕES COMPLEMENTARES\n'
    'Operacao nao sujeita a incidencia do ICMS Empresa optante pelo Simpl\n'
    'es Nacional\n'
    '\n'
    'RESERVADO AO FISCO\n'
    '\n'
    '\n'
    '<<<DANFE_SOL_E_LUZ_RECUT>>>\n'
    '<<<SOL_E_LUZ_ENDERECO>>>\n'
    '|ALAMEDA HUMAITA 0 COND GUARAJUBA S PREMIUS\n'
    '<<<SOL_E_LUZ_BAIRRO>>>\n'
    'GUARAJUBA MONTE GORDO |\n'
    '<<<SOL_E_LUZ_ITEM>>>\n'
    'TN3472COMP | TONER COMP BROTHER PDCPL $602- | 84439933 | 7 41 | S908 | UN 3 68,92 206,76\n'
    'Localizacao LE CL P3 N4\n'
    '<<<SOL_E_LUZ_ITEM>>>\n'
    'TNIT2COMP| TONER COMP BROTHER PDCPL 5602- | 84439933 | 7 41] 5908 | UN 3 68,92 206,76\n'
    'Localizacão LE CI PA Ná\n'
    '<<<SOL_E_LUZ_ITEM>>>\n'
    'TN3472COMP | TONER COMP BROTHER PPDCPL 5602- | 84439933 | 7 41 |] 5908 | UN 3 68,92 206,76\n'
    'Localivacao LE CL PI N4\n'
    '<<<SOL_E_LUZ_ITEM>>>\n'
    'TNMT2COMEP| TONER COMP BROTHER PDCPL S602- | 84439931 17 41] 5908 | UN E: 68,92 206.76\n'
    'Localizacão LE CI PA Ná\n'
    '<<<SOL_E_LUZ_ITEM>>>\n'
    'TN3472C OMP| TONER COMP BROTHER PeDCPL S602- | 84439933 77 41 | S908 ] UN 3 68,92 206,76\n'
    'Localizacao LE-CL PANS\n'
    '<<<SOL_E_LUZ_ITEM>>>\n'
    'TNISTICOMEP | TONER COMP BROTHER PDCPL 560 | 8443993% 17 41] 5908 | UN à n8,92 206,76\n'
    'Localização LE CI PA Ná\n'
    '<<<SOL_E_LUZ_ITEM>>>\n'
    'TN3472 COMP] TONER COMP BROTHER PTRX’PL S5602- | 84439933 [7 41 7] 5908] UN 4 68,92 306,76\n'
    'Loculizacna LE CL Pa N4\n'
    '<<<SOL_E_LUZ_ITEM>>>\n'
    'TN TICOMEP | TONER COMP BROTHER PDCPL 5002. | 844309034 |7 4] | 5908 | UN Í RS 206,76\n'
    'Localização LE CI] PA Na\n'
    '<<<SOL_E_LUZ_ITEM>>>\n'
    'TN347TICOMP] TONER COMP BROTHER PDCPL S6023- | 84439933 [7 Al] 2908 UN 5 68,93 206,76\n'
    'Loculizacno LE CL Pa Na\n'
    '<<<SOL_E_LUZ_ITEM>>>\n'
    'TNRITICOME | TONER COMP BROTHER PDCPL S60- | 844309334 17 41] 5908 UN 3 68,02 206,76\n'
    'Localização LE CI Pa Na'
)

NS = {'n': 'http://www.portalfiscal.inf.br/nfe'}


def _parse():
    dummy_path = "tests/dummy_danfe_sol_e_luz_nf2423.pdf"
    with open(dummy_path, "wb") as f:
        f.write(b"%PDF-1.4")
    try:
        extractor = SPPdfExtractor(dummy_path)
        extractor.raw_text = MOCK_TEXT
        extractor.from_ocr = True
        assert extractor._detect_layout() == LAYOUT_DANFE_PRODUTO
        nfe = extractor.parse()
    finally:
        os.remove(dummy_path)
    assert isinstance(nfe, NfeProduto)
    return nfe


def test_ide_numero_natureza_datas_tipo_e_protocolo():
    nfe = _parse()
    assert nfe.chave_acesso == "29261117974034000180550010000024231071344899"
    assert nfe.numero == "2423"
    assert nfe.serie == "1"
    assert nfe.tipo_operacao == "1"
    assert nfe.natureza_operacao == "Remessa de bem por conta de contrato de comodato"
    assert nfe.data_emissao.strftime("%d/%m/%Y") == "06/11/2026"
    assert nfe.data_saida_entrada.strftime("%d/%m/%Y %H:%M:%S") == "06/11/2026 09:31:00"
    assert nfe.protocolo_autorizacao == "129261308293034"
    assert nfe.protocolo_data_hora.strftime("%d/%m/%Y %H:%M:%S") == "06/11/2026 09:21:04"
    # O DANFE não imprime a hora de emissão: dhEmi sai 00:00:00 COM aviso.
    assert any("Hora de emissão não impressa" in a for a in nfe.avisos)


def test_emitente():
    e = _parse().emitente
    assert e.razao_social == "SOL E LUZ COMERCIO E SERVICOS EIRELI"
    assert e.cnpj_cpf == "17.974.034/0001-80"
    assert e.inscricao_estadual == "108434226"
    assert e.endereco.logradouro == "RUA JORGE NOVIS"
    assert e.endereco.numero == "333"
    assert e.endereco.complemento == "SALA 2 TERREO"
    assert e.endereco.bairro == "VILA LAURA"
    assert e.endereco.municipio == "SALVADOR"
    assert e.endereco.uf == "BA"
    assert e.endereco.codigo_municipio == "2927408"
    assert e.endereco.cep == "40270370"
    assert e.telefone == "(71) 3261-7495"


def test_destinatario_com_endereco_e_bairro_separados_pelo_recorte():
    """A página inteira funde as caixas ENDEREÇO e BAIRRO ("...S
    PREMIUSGUARAJUBA MONTE GORDO"); os recortes isolados só são aceitos
    porque, juntos, reconstroem exatamente a linha fundida."""
    d = _parse().destinatario
    assert d.razao_social == "PH GESTAO E CONSULTORIA SA"
    assert d.cnpj_cpf == "25.311.856/0001-09"
    assert d.inscricao_estadual is None
    assert d.endereco.logradouro == "ALAMEDA HUMAITA"
    assert d.endereco.numero == "0"
    assert d.endereco.complemento == "COND GUARAJUBA S PREMIUS"
    assert d.endereco.bairro == "GUARAJUBA MONTE GORDO"
    assert d.endereco.cep == "42840562"
    assert d.endereco.municipio == "CAMACARI"
    assert d.endereco.uf == "BA"
    assert d.endereco.codigo_municipio == "2905701"
    assert d.telefone == "(71) 3248-7400"


def test_recorte_que_nao_reconstroi_a_linha_fundida_vira_sentinela():
    d = danfe_sol_e_luz.destinatario(MOCK_TEXT, "ALAMEDA HUMAITA 0 COND GUARAJUBA", "S PREMIUS")
    assert d['logradouro'] is None and d['bairro'] is None


def test_totais_pela_identidade_contabil():
    v = _parse().valores
    assert (v.base_calculo_icms, v.valor_icms, v.base_calculo_icms_st, v.valor_icms_st) == (0, 0, 0, 0)
    assert v.valor_total_produtos == 206.76
    assert (v.valor_frete, v.valor_seguro, v.desconto, v.outras_despesas, v.valor_ipi) == (0, 0, 0, 0, 0)
    assert v.valor_total_nota == 206.76


def test_transporte_e_volumes():
    tr = _parse().transportador
    assert tr.razao_social == "Nenhum"
    assert tr.frete_por_conta == "1"
    assert tr.municipio == "SALVADOR"
    assert tr.uf == "BA"
    assert tr.especie == "CaixaPacote"
    assert tr.peso_bruto == 140.0
    assert tr.peso_liquido == 0.0
    # "1" impresso sai "|" no OCR: quantidade de volumes não é inventada.
    assert tr.quantidade_volumes is None


def test_item_por_maioria_das_leituras():
    nfe = _parse()
    assert len(nfe.itens) == 1
    it = nfe.itens[0]
    assert it.codigo == "TN3472COMP"
    assert it.ncm == "84439933"
    assert it.cst_icms == "741"
    assert it.cfop == "5908"
    assert it.unidade == "UN"
    assert it.quantidade == 3
    assert it.valor_unitario == 68.92
    assert it.valor_total == 206.76
    # Nenhuma leitura da descrição (fonte miúda) atinge maioria: sentinela + aviso.
    assert it.descricao == "Produto"
    assert any("Descrição do produto ilegível" in a for a in nfe.avisos)


def test_informacoes_complementares_emendam_quebra_no_meio_da_palavra():
    assert _parse().informacoes_complementares == (
        "Operacao nao sujeita a incidencia do ICMS Empresa optante pelo Simples Nacional")


def test_xml_final():
    nfe = _parse()
    root = ET.fromstring(NfeProdutoTransformer().transform(nfe))
    g = lambda p: root.find(p, NS).text  # noqa: E731
    assert g('.//n:ide/n:natOp') == "Remessa de bem por conta de contrato de comodato"
    assert g('.//n:ide/n:nNF') == "2423"
    assert g('.//n:ide/n:tpNF') == "1"
    assert g('.//n:ide/n:dhSaiEnt') == "2026-11-06T09:31:00-03:00"
    assert g('.//n:ide/n:cMunFG') == "2927408"
    assert g('.//n:emit/n:xNome') == "SOL E LUZ COMERCIO E SERVICOS EIRELI"
    assert g('.//n:emit/n:IE') == "108434226"
    assert g('.//n:dest/n:CNPJ') == "25311856000109"
    assert g('.//n:dest/n:enderDest/n:cMun') == "2905701"
    assert g('.//n:dest/n:indIEDest') == "9"
    icms = root.find('.//n:det/n:imposto/n:ICMS/n:ICMS40', NS)
    assert icms.find('n:orig', NS).text == "7" and icms.find('n:CST', NS).text == "41"
    assert g('.//n:det/n:prod/n:CFOP') == "5908"
    assert g('.//n:total/n:ICMSTot/n:vNF') == "206.76"
    assert g('.//n:transp/n:modFrete') == "1"
    assert g('.//n:transp/n:vol/n:pesoB') == "140.000"
    assert g('.//n:protNFe/n:infProt/n:nProt') == "129261308293034"


def test_gate_restrito_ao_cnpj_do_emitente_na_chave():
    assert danfe_sol_e_luz.eh_emitente("29261117974034000180550010000024231071344899")
    assert not danfe_sol_e_luz.eh_emitente("35260808463170000467550070002156241018889478")
    assert not danfe_sol_e_luz.eh_emitente("")
