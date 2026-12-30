# -*- coding: utf-8 -*-
r"""DANFSe v2.0 (LAYOUT_NACIONAL_REFORMA) ESCANEADA — Salvador/BA,
"STAUMMAQ 1.pdf" pág. 2: nota nº 4, EDSON JORGE DOS SANTOS FORROS E
DIVISORIAS (31.556.633/0001-04) -> STAUMMAQ, R$ 4.500,00.

Antes: Numero 2 e CodigoVerificacao "XXXX-XXXX". A chave de acesso desta
nota é ALFANUMÉRICA nos 10 últimos caracteres ("...4261270000PX6K9", lida
"Px6K9" pelo OCR); as buscas só-dígitos não a enxergavam e o número caía na
proximidade do rótulo "NÚMERO DA NFS-e", que pegava o "2" de "Ambiente
Gerador: 2". Agora a chave é aceita só autoverificada (topo = rodapé, UF,
CNPJ do prestador com DV e impresso, AAMM, nNFSe = número do rodapé).

`OCR_PAG2` é o retorno REAL de `_ocr_page(1)`."""
import os

from src.extractors.pdf_extractor import SPPdfExtractor, LAYOUT_NACIONAL_REFORMA
from src.transformers.abrasf_transformer import Abrasf201Transformer

CHAVE = "292740822315566330001040000000000004261270000PX6K9"

OCR_PAG2 = 'DANFSe v2.0\nDocumento Auxiliar da NFS-e\n\nCHAVE DE ACESSO DA NFS-e\n292740822315566330001040000000000004261270000Px6K9\n\nNÚMERO DA NFS-e COMPETÊNCIA DA NFS-e DATA E HORA DA EMISSÃO DA NFS-e\n\nMunicípio: Salvador - BA\nAmbiente Gerador: 2\nTipo de Ambiente: 1\n\n4 15/12/2026 15/12/2026 17:30:43 e\n\nNÚMERO DA DPS SÉRIE DA DPS DATA E HORA DA EMISSÃO DA DPS ) ú\n\n4 70000 15/12/2026 17:30:43 A autenticidade desta NFS-e pode ser verificada\npela leitura deste código QR ou pela consulta da\n\nEMITENTE DA NFS-e SITUAÇÃO DA NFS-e FINALIDADE chave de acesso no portal nacional da NFS-e\n\nPrestador NFS-e Gerada NFS-e regular\n\nPRESTADOR / FORNECEDOR CNPJ /CPF/NIF Indicador Municipal (Inscrição) Telefone\n\n31.556.633/0001-04 s\n\nMunicípio / Sigla UF\nSalvador / BA\n\nE-mail\n\nNome / Nome Empresarial\nEDSON JORGE DOS SANTOS FORROS E DIVISORIAS\n\nEndereço\nRUA JACOBINA, 000064, RIO VERMELHO\n\nSimples Nacional na Data de Competência\nOptante - Microempresa ou Empresa de...\n\nTOMADOR / ADQUIRENTE\n\nRegime de Apuração Tributária pelo SN\nRegime de apuração dos tributos federais e municipal pelo Simples Nacional\n\nCNPJ/CPF /NIF Indicador Municipal (Inscrição)\n02.370.080/0001-00 -\n\nNome / Nome Empresarial Município / Sigla UF\nSTAUMMAQ SERVICOS TECNICOS AUTOMACAO MOTORES E MAQUINAS LTDA Simões Filho / BA\n\nEndereço E-mail\nV URBANA, 01, CIA-SUL, CIA SUL -\n\n(71) 9612-0270\n\nCódigo IBGE / CEP\n2927408 / 41.940-160\n\nQUALITYFORROSEDIVISORIASOLIVE.COM\n\nTelefone\n\nCódigo IBGE / CEP\n2930709 /43.721-450\n\nO DESTINATÁRIO É O PRÓPRIO TOMADOR/ADQUIRENTE DA OPERAÇÃO\nINTERMEDIÁRIO DA OPERAÇÃO NÃO IDENTIFICADO NA NFS-e\n\nCódigo de Tributação Nacional/Municipal Código da NBS\n07.06.01/001 1.0106.50.00\n\nColocação de tapetes, carpetes, assoalhos, piso flutuante e congêneres, com material fornecido pelo tomador do serviço.\n\nSERVIÇO PRESTADO\n\nDescrição do Serviço\n\nLocal da Prestação / Sigla UF / País\nSimões Filho / BA / -\n\nReferente a forro PVC cor branca, relocamento de divisória eucatex-material e mão de obra, porta completa-material e mão de obra, isopor para fechamento dos buracos e 1 perfil\n\nbarra chata preta. Dados Bancários: Chave-pix 31556633000104 Banco Bradesco AG 3566 CC 45626-8.\n\nTRIBUTAÇÃO MUNICIPAL (ISSQN) Tipo de Tributação do ISSQN\n\nOperação Tributável Salvador / BA / -\nBC ISSQN Alíquota Aplicada Retenção do ISSQN\n- - Não Retido\n\nMunicípio / Sigla UF / País de Incidência do ISSQN\n\nISSQN Apurado\n\nContribuição Previdenciária - Retida\n\nTRIBUTAÇÃO FEDERAL (EXCETO CBS) | IRRF\n\nPIS - Débito Apuração Própria COFINS - Débito Apuração Própria Descrição Contrib. Sociais - Retidas\n\nContribuições Sociais - Retidas\n\nCST /cClassTrib\nmit efefoto\n\nRed. Alíquota IBS / Red. Alíquota CBS\na [ola\n\nAlíg. Efetiva Estadual - IBS\n\nTRIBUTAÇÃO IBS / CBS\n\nExclusões e Reduções da Base de Cálculo Base de Cálculo Após Exclusões e Reduções\nR$ 0,00 é\n\nAlíq. Efetiva Municipal - IBS Valor Apurado Municipal - IBS\n\nAlíquota - CBS Alíquota Efetiva - CBS\n\nValor Total Apurado - IBS\n\nVALOR TOTAL DA NFS-e VALOR DA OPERAÇÃO / SERVIÇO Desconto Incondicionado\nR$ 4.500,00 E\n\nTotal das Retenções (ISSQN / Federais) VALOR LÍQUIDO DA NFS-e Total do IBS/CBS\n\n- R$ 4.500,00 R$ 0,00\n\nINFORMAÇÕES COMPLEMENTARES\n\nTotais Aproximados dos Tributos cfe. Lei nº 12.741/2012: Alíquota no Simples Nacional: 7,84 %\n\nGo TA) Cúlio qo\n\nV\n\n11 UI\n\nO 8 lanço?\n\n—\n\nDATA CIENTIFICAÇÃ Nº NFS-e / CHAVE NFS-e\n\nfo)\ne\n\nIndicador de Operação / Código IBGE Incidência / Município Incidência / Sigla UF\n\nAlíquota - IBS UF /IBS Mun\nalia\n\nValor Apurado Estadual - IBS\n\nValor Total Apurado - CBS\n\nDesconto Condicionado\n\nVALOR LÍQUIDO DA NFS-e + IBS/CBS\nR$ 0,00\n\n4/ 292740822315566330001040000000000004261270000Px6K9\n'


def _parse(monkeypatch, texto, nome="dummy_danfse_v2_edson_4.pdf"):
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


def test_layout_v2():
    assert SPPdfExtractor("x.pdf")._detect_layout_page(OCR_PAG2) == LAYOUT_NACIONAL_REFORMA


def test_numero_4_e_chave_como_codigo_verificacao(monkeypatch):
    n = _parse(monkeypatch, OCR_PAG2)
    assert n.numero == "4"
    assert n.codigo_verificacao == CHAVE
    assert len(CHAVE) == 50 and CHAVE.startswith("2927408") and CHAVE[9:23] == "31556633000104"
    assert CHAVE[23:36].lstrip("0") == "4"
    assert not any("verificação" in a.lower() for a in n.avisos)
    xml = Abrasf201Transformer().transform(n)
    xml = xml.decode("utf-8") if isinstance(xml, bytes) else str(xml)
    assert "<Numero>4</Numero>" in xml
    assert f"<CodigoVerificacao>{CHAVE}</CodigoVerificacao>" in xml
    assert n.valores.valor_servicos == 4500.00  # inalterado


def test_ocorrencias_divergentes_nao_validam(monkeypatch):
    """Topo e rodapé diferentes: nada é aceito (comportamento anterior)."""
    t = OCR_PAG2.replace("4/ 292740822315566330001040000000000004261270000Px6K9",
                         "4/ 292740822315566330001040000000000004261270000Px6K8")
    n = _parse(monkeypatch, t)
    assert n.codigo_verificacao == "XXXX-XXXX"
    assert n.codigo_verificacao != CHAVE


def test_numero_do_rodape_diferente_nao_valida(monkeypatch):
    n = _parse(monkeypatch, OCR_PAG2.replace("4/ 2927408", "7/ 2927408"))
    assert n.codigo_verificacao == "XXXX-XXXX"


def test_cnpj_nao_impresso_nao_valida(monkeypatch):
    n = _parse(monkeypatch, OCR_PAG2.replace("31.556.633/0001-04", "31.556.633/0001-05"))
    assert n.codigo_verificacao == "XXXX-XXXX"


def test_digito_verificador_da_chave_alfanumerica():
    """DV módulo 11 (ASCII − 48, pesos 2..9): confere a chave desta nota e
    chaves de PDFs DIGITAIS do corpus; recusa a troca O/0 do OCR vista em
    scans reais (o par correto, conferido na imagem, passa)."""
    dv_ok = SPPdfExtractor._chave_alfanumerica_dv_ok
    assert dv_ok(CHAVE)
    for digital in ("2903201220257592200015200000000000422612700008Q4A6",
                    "292740822553485570001000000000000027261270000HGMG7",
                    "221100122052879710001880000000000455261270000W7141",
                    "2927408226264330600011300000000000062612700000X0E2"):
        assert dv_ok(digital)
    for errado, certo in (("29305012248682757000139000000000009126127000060U00",
                           "29305012248682757000139000000000009126127000060UO0"),
                          ("292740822284833530001090000000000017261270000WNSIO",
                           "292740822284833530001090000000000017261270000WNSI0"),
                          ("292740822539368610001420000000000052261270000UQUCO",
                           "292740822539368610001420000000000052261270000UQUC0")):
        assert not dv_ok(errado) and dv_ok(certo)


def test_dv_errado_nao_valida(monkeypatch):
    """Topo e rodapé IGUAIS mas com o DV errado (troca de caractere do OCR
    repetida nas duas ocorrências): nada aceito."""
    n = _parse(monkeypatch, OCR_PAG2.replace("0000Px6K9", "0000Px6K8"))
    assert n.codigo_verificacao == "XXXX-XXXX"
