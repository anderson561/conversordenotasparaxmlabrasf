# -*- coding: utf-8 -*-
r"""DANFSe v2.0 (LAYOUT_NACIONAL_REFORMA) ESCANEADA, Simões Filho/BA — NFS-e
nº 2600000001092, SOTREQ S/A (34.151.100/0057-95) -> SINAL CONSTRUTORA LTDA
(33.811.381/0001-48), item 14.01, R$ 8.348,02, ISSQN 3% = 250,44 não retido,
INSS retido 918,28, contribuições sociais retidas (PIS/COFINS/CSLL) 388,18,
total das retenções 1.306,46, líquido 7.041,56 (achado real 2026-12-10).

Antes (leitura da página POR LINHA da grade, entidades legíveis — a
reconstrução pela grade não rodava): BC ISSQN 8,35, ISSQN 8.348,02, INSS e
contribuições sociais 0, líquido 8.348,02, e-mail colado no bairro ("CIA SUL
daniel beloGdsotreg com.br", "NOVA POJUCA financeirogysinalconstrutora. com")
e discriminação genérica.

`OCR_POR_LINHA` é a leitura REAL da página inteira (a que não fecha BC x
alíquota = ISSQN); `OCR_CELULAS` é o retorno REAL de `_extract_via_ocr`
depois do fix — o texto reconstruído pela grade + as linhas sintéticas
`DFV2GR_*` (ver `danfse_v2_grade_por_linha`)."""
import os

import pytest

from src.extractors import danfse_v2_grade_por_linha as dfgr
from src.extractors.pdf_extractor import SPPdfExtractor
from src.transformers.abrasf_transformer import Abrasf201Transformer

OCR_CELULAS = "N FSe Nota Fiscal d\nServiço Eletrônica\nCHAVE DE ACESSO DA NFS-E\n29307091234151100005795260000000109226110005260955\nNÚMERO DA NFS-E\n2600000001092\nNUMERO DA DPS\n260000000000142\nEMITENTE DA NFS-E\nPrestador\n\nsopa\ne\nDocumento Auxiliar da NFS-e\nCOMPETÊNCIA DA NFS-E\n30/11/2026\nSÉRIE DA DPS\n70000\nSITUAÇÃO DA NFS-E\nNFS-e Gerada\n\nDATA E HORA DA EMISSÃO DA NFS-\nE\n30/11/2026 11:31:37\nDATA E HORA DA EMISSÃO DA DPS\n30/11/2026 11:31:37\nFINALIDADE\nNFS-e regular\n\nA autenticidade desta NFS-e pode ser\nleitura deste código QR\nerificada\nonto grbeeo ec\nnacional da NFS-e\n\nPRESTADOR / FORNECEDOR\nNome / Nome Empresariat\nSOTREQ S/A\nEndereço\nVia Urbana, 5520, CIA SUL\nSimples Nacional na Data de Competência\nNão Optante\n\n34.151.100/0057-95\nRegime de Apuração Tributária peto SN\n\n— Indicador Municipal Inscriç\n19668\nMunicipio / Sigla UF\nSimões Filho / BA\nE-mail\ndaniel belogdsotreg comb\n\nção)\n.br\n\nna SE\n(71) 2107-7590\nCódigo IBGE / CEP\n2930709 ! 43721-450\n\nTOMADOR DO SERVIÇO\nNome / Nome Empresarial\nSINAL CONSTRUTORA LTDA\nEndereço\nRUA Z EVANGELINA SIQUEIRA DIAS, 9995, NOVA POJUCA\n\nCNPJ/CPF) NIF\n33.811.381/0001-48\nSTINATÁRIO E O\nRIO DA O!\nÇ\nINTERM\n\nindicador Municipal flascrição)\n-\nMunicípio / Sígia UF\nPojuca / BA\nE-mail\nfinanceirogysinalconstrutora. com\nIDE!\n\no\n\nTelefone\nCódigo IBGE / CEP\n2925204 / 48120-000\n\nSERVIÇO PRESTADO\nLubrificação, limpeza, lustração, revisão, carga e recarga, conserto, restauração, blindagem, manutenção e conservação de máquinas, veículos. aparelho\nDescrição do Serviço\n0S'8706377601 4000121922 Modelo: 323-010LN3 AA Série BR970086 CPG: 92 Pedido REVISÃO 500\nTRIBU O MUNICIPAL (ISSQN)\nRegime Especial de Tributação do ISSQN\nNenhum\nBenefício Municipal\n.\nBC ISSQN\nR$ 8.348,02\n\nTódigo de Tributação Nacional / Municipal Código da NES\n14.01.01/7-\nTipo de 1\ndo ISSQN\nOperação tributável\nTipo de Imunidade do ISSQN\n-\nCálculo do BM\nR$ 0,00\nAlíquota Aplicada\n3,00%\n\nADO NA NF S-e\n120018900\nMuni 1 Sigla UF | Pais de\nSimões Fiino / BA / BR\nSuspensão da Exigibilidade do ISSQN\nNão\nTotal Deduções/Reduções\nR$ 0,00\nRetenção do ISSQN\nNão Retido\n\nta do ISSQN\n\nTocai da Prestação / Sigia UF / Pais\nSimões Filho / BA / BR\nNúmero Processo Suspensão\n>\nDesconto Incondicionado\n-\nISSQN Apurado\nR$ 250,44\n\nTRIBUTAÇÃO FEDERAL (EXCETO\ncEs)\nPIS - Débito Apuração Própria\nTRIBUTAÇÃO BS/cBS\nExclusões e Reduções da Base de Cálculo\nR$ 250,44\nAlia. Efetiva Municipal -IBS\n0,00%\nValor Total Apurado - IBS\nR$ 8,10\n\nO RE\nCOFINS - Débito Apuração Própria\nCSTicCiassTrib\n000 / 000001\nBase de Cálculo Após Exclusões e\nReduções\nR$ 8.097,58\nValor Apurado Municipal -IBS\nR$0,00\nAlíquota - CBS\n0,90%\n\nContribuição Previdenciária - Retido\nR$918,28\nDescrição Contrib. Sociais - Retidas\nPIS/COFINS/CSLL Retidos\nIndicador de Operação / Código IBGE Incidência / Município Incidência / Sigia UF\n100302 / 2925204 / Pojuca / BA\nRed. Alíquota IBS / Red. Alíquota CBS\n-1-1-\nAlig. Efetiva Estadual - IBS\n0,10%\nAlíquota Efetiva - CBS\n0,90%\n\nContribuições Sociais -\nR$ 388,18\nAlíquota - IBS UF /IBS Mun\n0,10% / 0,00%\nValor Apurado Estadual - IBS\nR$ 8,10\nVaior Total Apurado - CBS\nR$72,88\n\nVALOR TOTAL DA NFS-E\nTotal das Retenções (ISSQN / Federais)\nR$ 1.306,46\n\nVALOR DA OPERAÇÃO | SERVIÇO\nR$ 8.348,02\nVALOR LÍQUIDO DA NF S-e\nR$7.041,56\n\nDesconto Incondicionado\nTotal do IBS/CBS\nR$ 80,98\n\nDesconto Condicionado\nVALOR LÍQUIDO DA NFS-e + IBSICBS\nR$ 7.041,56\n\nINFORMAÇÕES COMPLEMENTARES\nTotais Aproximados dos Tributos cfe Lei nº 12.741/2012: Federais: -; Estaduais: -, Municipais. -\n\nDATA CIENTIFICAÇÃO\n\n2600000001092 / 29307091234151100005795260000000109226110005260955\nDFV2GR_GRADE_RECONSTRUIDA: valores\nDFV2GR_DESCRICAO: OS 8706377601 4000121922 Modelo: 323-010LN3 AA Série BR970086 CPG: 92 Pedido REVISÃO 500\nDFV2GR_DESCRICAO_DIVERGENCIAS: 323-010LN3 (também lido 323-01QLN3); BR970086 (também lido BRI970086)"

OCR_POR_LINHA = "N FSe Nota Fiscal d sopa\ne\nServiço Eletrônica Documento Auxiliar da NFS-e\n\nCHAVE DE ACESSO DA NFS-E\n29307091234151100005795260000000109226110005260955\nNÚMERO DA NFS-E COMPETÊNCIA DA NFS-E DATA E HORA DA EMISSÃO DA NFS-\n2600000001092 30/11/2026 E\n30/11/2026 11:31:37\nNUMERO DA DPS SÉRIE DA DPS DATA E HORA DA EMISSÃO DA DPS\n260000000000142 70000 30/11/2026 11:31:37 A autenticidade desta NFS-e pode ser\nerificada leitura deste código QR\n\nEMITENTE DA NFS-E SITUAÇÃO DA NFS-E FINALIDADE onto grbeeo ec\nPrestador NFS-e Gerada NFS-e regular nacional da NFS-e\nPRESTADOR / FORNECEDOR ) , do sc: ij\n\n34 151.100/0057-95 19668 (71) 2107-7590\nNome / Nome Empresarial Município / Sígia UF Código IBGE (CEP\nSOTREQ S/A Simões Filho / BA 2930709 ! 43721-450\nEndereço Email\nVia Urbana, 5520, CIA SUL daniel beloGdsotreg com.br\nSimples Nacional na Data de Competência Regime de Apuração Tributária pelo SN\nNão Optante a\nTOMADOR DO SERVIÇO CNPJ/CPF) NIF indicador Municipal flascrição) Telefone\n\n33.811.381/0001-48 - E:\nNome / Nome Empresarial Município / Sígia UF Código IBGE /CEP\nSINAL CONSTRUTORA LTDA Pojuca / BA 2925204 / 48120-000\nEndereço E-mail\nRUA Z EVANGELINA SIQUEIRA DIAS, 9995, NOVA POJUCA financeirogysinalconstrutora. com\n\nSTINATÁRIO E O o\nINTERM RIO DA O! Ç IDE! ADO NA NF S-e\n\nSERVIÇO PRESTADO Tódigo de Tributação Nacional / Municipal Código da NES Tocai da Prestação / Sigia UF / Pais\n\n14.01.01/7- 120018900 Simões Filho / BA / BR\n\nLubrificação, limpeza, lustração, revisão, carga e recarga, conserto, restauração, blindagem, manutenção e conservação de máquinas, veículos. aparelho\nDescrição do Serviço\n0S'8706377601 4000121922 Modelo: 323-010LN3 AA Série BR970086 CPG: 92 Pedido REVISÃO 500\n\nTRIBU O MUNICIPAL (ISSQN) Tipo de 1 do ISSQN Muni 1 Sigla UF | Pais de ta do ISSQN\nOperação tributável Simões Fiino / BA / BR\nRegime Especial de Tributação do ISSQN Tipo de Imunidade do ISSQN Suspensão da Exigibilidade do ISSQN Número Processo Suspensão\nNenhum - Não >\nBenefício Municipal Cálculo do BM Total Deduções/Reduções Desconto Incondicionado\n. R$ 0,00 R$ 0,00 -\nBC ISSQN Alíquota Aplicada Retenção do ISSQN ISSQN Apurado\nR$ 8.348,02 3,00% Não Retido R$ 250,44\nTRIBUTAÇÃO FEDERAL (EXCETO TRRT Contribuição Previdenciária - Retido Contribuições Sociais -\nces) » R$918,28 R$ 388,18\nPIS - Débito Apuração Própria COFINS - Débito Apuração Própria Descrição Contrib. Sociais - Retidas\n- PIS/COFINS/CSLL Retidos\nTRIBUTAÇÃO I8S/ CBS CSTicCiassTrib Indicador de Operação / Código IBGE Incidência / Município Incidência / Sigia UF\n000 / 000001 100302 / 2925204 / Pojuca / BA\nExclusões e Reduções da Base de Cálculo Base de Cálculo Após Exclusões e Red. Alíquota IBS / Red. Alíquota CBS Alíquota - IBS UF /IBS Mun\nR$ 250,44 Reduções -1-1- 0,10% / 0,00%\nR$ 8.097,58\nAlia. Efetiva Municipal -IBS Valor Apurado Municipal -IBS Alig. Efetiva Estadual - IBS Valor Apurado Estadual - IBS\n0,00% R$ 0,00 0,10% R$ 8,10\nValor Total Apurado - BS Alíquota -CBS Alíquota Efetiva - CBS Vaior Total Apurado - CBS\nR$ 8,10 0,90% 0,90% R$72,88\nVALOR TOTAL DA NFS-E VALOR DA OPERAÇÃO / SERVIÇO Desconto Incondicionado Desconto Condicionado\nR$ 8.348,02 à Es\nTotal das Retenções (ISSQN / Federais) VALOR LÍQUIDO DA NF S-e Total do IBS/ICBS VALOR LÍQUIDO DA NFS-e + IBSICBS\nR$ 1.306,46 R$ 7.041,56 R$ 80,98 R$ 7.041,56\n\nINFORMAÇÕES COMPLEMENTARES\n\nTotais Aproximados dos Tributos cfe Lei nº 12.741/2012: Federais: -; Estaduais: -, Municipais. -\n\nDATA CIENTIFICAÇÃO\n2600000001092 / 29307091234151100005795260000000109226110005260955\n\n"


def _parse(monkeypatch, texto=OCR_CELULAS, nome="dummy_danfse_v2_sotreq_1092.pdf"):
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


def test_gatilho_leitura_por_linha_nao_fecha_e_celulas_fecham():
    """O juiz da troca no `_ocr_page`: a leitura por linha NÃO fecha BC x
    alíquota = ISSQN Apurado; a reconstruída pela grade fecha."""
    ext = SPPdfExtractor("dummy.pdf")
    assert ext._danfse_v2_valores_fecham(OCR_POR_LINHA) is False
    celulas = OCR_CELULAS.split("\n" + dfgr.MARC_GRADE)[0]
    assert ext._danfse_v2_valores_fecham(celulas) is True
    assert ext._danfse_v2_entidades_legiveis(celulas)


def test_identificacao_e_entidades(monkeypatch):
    nota = _parse(monkeypatch)
    assert nota.numero == "2600000001092"
    assert nota.competencia.strftime("%d/%m/%Y") == "30/11/2026"
    assert nota.servico_codigo == "1401"
    p, t = nota.prestador, nota.tomador
    assert (p.cnpj_cpf, p.razao_social) == ("34151100005795", "SOTREQ S/A")
    pe = p.endereco
    assert (pe.logradouro, pe.numero, pe.bairro) == ("Via Urbana", "5520", "CIA SUL")
    assert (pe.municipio, pe.uf, pe.codigo_municipio, pe.cep) == ("Simões Filho", "BA", "2930709", "43721450")
    assert (t.cnpj_cpf, t.razao_social) == ("33811381000148", "SINAL CONSTRUTORA LTDA")
    te = t.endereco
    assert (te.logradouro, te.numero, te.bairro) == ("RUA Z EVANGELINA SIQUEIRA DIAS", "9995", "NOVA POJUCA")
    assert (te.municipio, te.uf, te.codigo_municipio, te.cep) == ("Pojuca", "BA", "2925204", "48120000")
    # E-mails ilegíveis no scan ("daniel belogdsotreg comb", sem "@"): não
    # viram e-mail fabricado nem vazam para o bairro.
    assert p.email is None and t.email is None


def test_valores(monkeypatch):
    v = _parse(monkeypatch).valores
    assert v.valor_servicos == pytest.approx(8348.02)
    assert v.base_calculo == pytest.approx(8348.02)
    assert v.aliquota == pytest.approx(0.03)
    assert v.valor_iss == pytest.approx(250.44)
    assert not v.iss_retido and v.valor_iss_retido == 0
    assert v.valor_inss == pytest.approx(918.28)
    assert v.valor_contribuicoes_sociais_retidas == pytest.approx(388.18)
    assert (v.valor_ir, v.valor_pis, v.valor_cofins, v.valor_csll) == (0, 0, 0, 0)
    assert v.valor_liquido_nfse == pytest.approx(7041.56)
    # Conferências cruzadas impressas na própria nota.
    assert round(v.base_calculo * v.aliquota, 2) == pytest.approx(v.valor_iss)
    assert round(v.valor_servicos - v.valor_inss - v.valor_contribuicoes_sociais_retidas, 2) \
        == pytest.approx(v.valor_liquido_nfse)


def test_discriminacao_relida_com_aviso(monkeypatch):
    nota = _parse(monkeypatch)
    assert nota.discriminacao == ("OS 8706377601 4000121922 Modelo: 323-010LN3 AA Série BR970086 "
                                  "CPG: 92 Pedido REVISÃO 500")
    aviso = next(a for a in nota.avisos if "Discriminação lida por OCR" in a)
    # O OCR leu "010LN3" na maioria dos zooms; a divergência vai no aviso.
    assert "323-01QLN3" in aviso and "confira" in aviso


def test_xml_abrasf(monkeypatch):
    xml = Abrasf201Transformer().transform(_parse(monkeypatch))
    for tag, val in (("BaseCalculo", "8348.02"), ("ValorIss", "250.44"), ("ValorInss", "918.28"),
                     ("OutrasRetencoes", "388.18"), ("ValorLiquidoNfse", "7041.56"),
                     ("IssRetido", "2"), ("ItemListaServico", "1401"), ("Bairro", "CIA SUL"),
                     ("Bairro", "NOVA POJUCA")):
        assert f"<{tag}>{val}</{tag}>" in xml, tag
    assert "daniel" not in xml and "financeiro" not in xml


def test_xml_conjunto_pcc_combinada_em_csll(monkeypatch):
    from src.transformers.conjunto_dados_transformer import ConjuntoDadosTransformer
    xml = ConjuntoDadosTransformer().transform(_parse(monkeypatch))
    for tag, val in (("BaseCalculo", "8348,02"), ("ValorIss", "250,44"), ("ValorInss", "918,28"),
                     ("ValorCsll", "388,18"), ("ValorPis", "0,00"), ("ValorCofins", "0,00"),
                     ("OutrasRetencoes", "0,00"), ("ValorLiquidoNfse", "7041,56"), ("IssRetido", "2")):
        assert f"<{tag}>{val}</{tag}>" in xml, tag


# Leituras REAIS do recorte da "Descrição do Serviço" (zoom, limiar, texto).
LEITURAS_DESCRICAO = [
    (3, None, 'OS 8706377601 4000121922 Modelo: 323-010LN3 AA Série BR970086 CPG: 92 Pedido REVISÃO 500'),
    (3, 200, 'OS 8706377601 4000121922 Modelo 323-010LN3 AA Série BRI970086 CPG 92 Pedido REVISÃO 500'),
    (4, None, 'OS 8706377601 4000121922 Modeio: 323-010LN3 AA Série BR970086 CPG: 92 Pedido REVISÃO 500'),
    (4, 200, 'OS 8706377601 4000121922 Modelo 323-010LN3 AA Série BR970086 CPG 92 Pedido REVISÃO 500'),
    (5, None, 'OS 8706377601 4000121922 Modeio: 323-010LN3 AA Série BR970086 CPG: 92 Pedido. REVISÃO 500'),
    (5, 200, 'OS 8706377601 4000121922 Modeto 323-01QLN3 AA Série BR970086 CPG 92 Pedido REVISÃO 500'),
    (6, None, 'OS 8706377601 4000121922 Modelo: 323-010LN3 AA Série BR970086 CPG: 92 Pedido REVISÃO 500'),
    (6, 200, 'OS 8706377601 4000121922 Modelo 323-010LN3 AA Série BR970086 CPG 92 Pedido REVISÃO 500'),
    (8, None, 'OS 8706377601 4000121922 Modeto: 323-010LN3 AA Série BR970086 CPG: 92 Pedido REVISÃO 500'),
    (8, 200, 'OS 8706377601 4000121922 Modelo 323-010LN3 AA Série BR970086 CPG 92 Pedido REVISÃO 500'),
]


def test_votar_descricao_token_a_token():
    linha, div = dfgr.votar_descricao(LEITURAS_DESCRICAO)
    assert linha == "OS 8706377601 4000121922 Modelo: 323-010LN3 AA Série BR970086 CPG: 92 Pedido REVISÃO 500"
    assert div == ["323-010LN3 (também lido 323-01QLN3)", "BR970086 (também lido BRI970086)"]


def test_votar_descricao_sem_maioria_nao_preenche():
    # Um só zoom, ou empate de leituras numa posição: nada é devolvido.
    assert dfgr.votar_descricao([(3, None, 'OS 123'), (3, 200, 'OS 123')]) is None
    assert dfgr.votar_descricao([(3, None, 'OS 123'), (4, None, 'OS 128')]) is None
