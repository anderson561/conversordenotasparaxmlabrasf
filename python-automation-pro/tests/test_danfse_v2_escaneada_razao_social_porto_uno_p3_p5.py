# -*- coding: utf-8 -*-
r"""DANFSe v2.0 escaneada (`danfse_nacional_reforma`) — razão social do PRESTADOR.

Achado real 2026-11-30, lote PORTO UNO ("Scan2026-11-30_094658.pdf"):

* pág. 3, NF 2 (Salvador/BA, MEI): o OCR despeja CNPJ / "Nome / Nome
  Empresarial" / Endereço do prestador ANTES do cabeçalho "PRESTADOR /
  FORNECEDOR"; o bloco só tinha as colunas da direita e a linha "Salvador /
  BA" virava a razão social. Esperado: "69.042.459 RAFAEL MOTA DOS SANTOS"
  (nome empresarial do MEI, com o prefixo do CNPJ, como impresso).
* pág. 5, NF 149367 (Curitiba/PR): o OCR lê "PRESTADOR! FORNECEDOR" (barra
  como "!") e o prestador saía "Prestador Não Identificado" / CNPJ zerado.
  Esperado: "CHAVES NA MAO LTDA." e CNPJ 43.853.784/0001-03 (impresso).

Os textos abaixo são o OCR REAL dessas páginas (texto, não PDF).
"""
import os

from src.extractors.pdf_extractor import SPPdfExtractor

OCR_PAGINA_3 = "\nN FSo Nota Fiscal de\nServiço eletrônica\n\nDANFSe v2.0\nDocumento Auxiliar da NFS-e\n\nMunicípio: Salvador - BA\nAmbiente Gerador: 2\nTipo de Ambiente: 1\n\n69.042.459/0001-54\nNome / Nome Empresarial\n69.042.459 RAFAEL MOTA DOS SANTOS\nEndereço\nRUA DOUTOR BOUREAU, 45, COSTA AZUL\n\nSimples Nacional na Data de Competência Regime de Apuração Tributária pelo SN\nOptante - Microempreendedor Individua... -\n\nCHAVE DE ACESSO DA NFS-e\n29274082269042459000 154000000000000226106707970135\nNÚMERO DA NFS-e COMPETÊNCIA DA NFS-e DATA E HORA DA EMISSÃO DA NFS-e\n2 j 15/09/2026 07/10/2026 15:23:56\nnuMERo) DA DPS SÉRIE DA DPS DATA E HORA DA EMISSÃO DA DPS\n70000 07/10/2026 15:23:56 A dutmiciiado desta NFS-e pode ser verificada\nE pela leitura deste código QR la consulta di\nEMITENTE DA NFS-e SITUAÇÃO DA NFS-o FINALIDADE Eiave'da acosso fo perl naclonalda NES 6\nPrestador NFS-e MEI -\nPRESTADOR / FORNECEDOR CNPJ/CPF /NIF Indicador Municipal (Inscrição) Telefone\n\nMunicípio / Sigla UF\nSalvador / BA\n\nE-mail\nsomosconteudoorganico(Ogmail.com\n\n(71) 99133-6393\n\nCódigo IBGE / CEP\n29.27408 | 41.760-050\n\nTOMADOR / ADQUIRENTE CNPJ / CPF / NIF\n04.022.897/0001-05\n\nNome / Nome Empresarial\nPORTO UNO AGENCIA DE IMOVEIS LTDA\n\nEndereço\nSALVADOR, 1057, SALA 2013 TORRE EUROPA SALVADOR SHOPPING BUSINESS,\nCAMINHO DAS ARVORES\n\nIndicador Municipal (Inscrição)\n\nMunicípio / Sigla UF\nSalvador / BA\n\nE-mail\n\nTelefone\n\nCódigo IBGE / CEP\n29.27408 / 41.820-790\n\nINTERMEDIÁRIO DA OPERAÇ\n\nDESTINATÁRIO DA OPERAÇÃO NÃO IDENTIFICADO NA NFS-e\nO NÃO IDENTIFICADO NA NES-e\n\nCódigo do Tributação Nacional/Municipal\n\nSERVIÇO PRESTADO\n13.03.01/-\n\nDescrição do Serviço\nAtividades de pós-produção cinematográfica, de vídeos\n\nCódigo da NES\n1.2501.39.00\n\nFotografia e cinematografia, inclusive revelação, ampliação, cópia, reprodução, trucagem & congêneres.\n\nLocal da Prostação | Sigla UF / Pais\nSalvador / BA / -\n\nTRIBUTAÇÃO MUNICIPAL (ISSQN) Tipo de Tributação do ISSQN\nOperação Tributável\n\nBC ISSQN Alíquota Aplicada\n\nSalvador / BA / -\n\nRetenção do ISSQN\nNão Retido\n\nTRIBUTAÇÃO FEDERAL (EXCETO CBS) IRRF\n\nCOFINS - Débito Apuração Própria\n\nPIS - Dóbito Apuração Própria\n\noniribuição Previdenciária - Retida\n\nDescrição Contrib. Sociais - Retidas\n\nCST/ cClassTrib\nbjo\n\nExclusões e Reduções da Base de Cálculo Base de Cálculo Após Exclusões e Reduções\nR$ 0,00 -\n\nAliq. Efetiva Municipal - IBS\n\nTRIBUTAÇÃO IBS/CBS\n\nValor Apurado Municipal - IBS\n\nValor Total Apurado -IBS Alíquota - CBS\n\nindicador de Operação / Código IBGE Incidência / Município Incidência / Sigla ur\n\n=fel=l-\n\nRed. Alíquota IBS / Red. Alíquota CBS\naff\n\nAli. Efetiva Estadual - IBS\n\nAliquota Efetiva - CBS\n\nAliquota - IBS UF /1BS Mun\nii\nValor Apurado Estadual - IBS\n\nValor Total Apurado - CBS\n\nVALOR DA OPERAÇÃO | SERVIÇO\nR$ 1.200,00\n\nTotal das Retenções (ISSQN / Federais) R$ta LÍQUIDO DA NFS-e\n\nVALOR TOTAL DA NFS-e\n\nDesconto Incondicionado\nTotal do IBSICBS\nR$ 0,00\n\nDesconto Condicionado\nVALOR LÍQUIDO DA NFS-o + IBS/CBS\nR$ 0,00\n\nINFORMAÇÕES COMPLEMENTARES\n\nIDENTIFICAÇÃO E ASSINATURA\n\nDATA CIENTIFICAÇÃO:\n\nInf. Cont.: Dados Bancários para Pagamento: Banco: Inter (077) Agência: 0001 Conta: 05!\nTotais aproximados dos Tributos cfe. Lei nº 12.741/2012: Federais: -; Estaduais: -; Municipais: -;\n\n57616832 PIX: 69.042,459/0001-54 (CNPJ)\n\nNº NFS-e / CHAVE NFS-e\n\n21 292740822690424590001 54000000000000226106707970135\n\n"

OCR_PAGINA_5 = '\nN FSe Nota Fiscal de\nServiço Eletrônica\n\nDANFSe v2.0\nDocumento Auxiliar da NFS-e\n\nMunicípio: Curitiba - PR\nAmbiente Gerador: Produção Nacional\nTipo de Ambiente: Produção\n\nCHAVE DE ACESSO DA NFS-E\n41069022243853784000103000000014936726 1045184779\n\nNÚMERO DA NFS-E COMPETÊNCIA NES-E DATA E HORA DA EMISSÃO DA NFS-E\n| 149367 2026 29/10/2026 16:22:33\njets DA DPS JA DPS DATA E HORA DA EMISSÃO DA DPS A ticidad\n9207 R = autenticidade desta NFS-e pode ser\nOR NEES o) ) , 29/10/2026 16:21:33 verificada pela leitura deste código QR ou pela\nEl E si AO DA + FINALIDADE consulta da chave de acesso no portal nacional\nPrestador S-e Gerada NFS-e regular da NFS-e\nPRESTADOR! FORNECEDOR ça INIF j INDICADOR MUNICIPAL (INSCRIÇÃO) TELEFONE\n43.853.784/0001-03 9749089 (41) 99733-0313\nNOME / NOME EMPRESARIAL MUNICÍPIO / SIGLA UF CÓDIGO IBGE / CEP\nCHAVES NA MAO LTDA, Curitiba / PR 4106902 / 80020-100\nENDEREÇO EMAIL\n\nPC. TIRADENTES, 000320, Centro\nSIMPLES NACIONAL NA DATA DE COMPETÊNCIARES:\nNão Optante E)\n\nE DE APURAÇÃO TRIBUTÁRIA PELO SN\n\nfinanceiro(ychavesnamao.com.br\n\nCNES CPF) NH A\nTOMADOR! ADQUIRENTE a , INDIGADOR MUNICIPAL (INSCRIÇÃO) TELEFONE\nek: 00 1-05 - -\nNOME / NOME EMPRESARIAL MUNICÍPIO / SIGLA UF CÓDIGO IBGE / CEP\nPORTO UNO AGENCIA DE IMOVEIS LTDA Salvador / BA 2927408 | 41820-790\nENDEREÇO E-MAIL\nAlameda Salvador, 1057, Caminho das Arvores anaritaQ)portouno.com.br\nSERVIÇO PRESTADO E ac Código NB! Loca ia Prestação/Sigla UF/Pais\n01 1 114062000 Curitiba (PR)\nDESCRIÇÃO DO CÓDIGO DE TRIBUTAÇÃO NACIONA UNICIP/\n\nProcessamento de dados, textos, imagens, videos. paginas elo”\n\nDESCRIÇÃO DO SERVIÇO\nREFERENTE PRESTACAO DE SERVICOS: PARCELA 38\n* PORTAL CHAVES NA MAO *\n\nricas, aplicativos e sistemas de\n\ninformacao, entre outros formatos, e congeneres.\n\nTip Tributaç 1SQN\n\nMunicípio/Sigla UF/País Incidência ISSQN\nTRIBUTAÇÃO MUNICIPAL (ISSQN) Operação tributável Curitiba / PR\nRegime Especial de Tributação ISSQN Tipo Imunidade 155ON Suspenção Exigibilidade ISSQN Número Processo Suspensão\nNenhum - Não -\nBenefício Municipal Gáleuto do BM Total Deduções/Reduções Desconto Incondicionado\nBC ISSQN Ali aplica: Retenção do ISSON ISSQN Apurado\nR$571,00 5.00 Não Retido R$ 28,55\nRe Contribuição Previdenciária - Retida Contribuições Sociais - Retidas\nTRIBUTAÇÃO FEDERAL . . .\nPIS - Débito Apuração Própria co Débito Própria Descrição Contrib. Sociais - Retidas\no CsTKC asstrib . Indicador de Operação/Código IBGE Incidência/Munícípio Incidência/Sigla UF\nTRIBUTAÇÃO IBSICBS 009 1 000001 100301 | 2927408 ! Salvador /\nExclusões e Reduções da Base de Cálculo Baso de Cálculo Após Exclusões e Reduções Red, Aliquota IBS / Red. Alíquota CBS Alíquota - IBS UFABS Mun\nR$ 28,55 42,45 - 0,10 % / 0,00 %\nAlig. Efetiva Municipal - IBS Valor Apurado Municipal» BS Alig. Efetiva Estadual - IBS Valor Apurado Estadual - IBS\n- 0,10 % R$ 0,54\nValor Total Apurado - 18s Are -CBS Alíquota Efetiva - ces Valor Total Apurado - cBs\nR$ 0,54 0,90% 0,90 % R$4,88\nVALOR DA OPERAÇÁOISERVIÇO Desconto Incondicionado Desconto Condicionado\nVALOR TOTAL DA NFS-e sad\nR$ 571,00 Z N\nTotal das Retenções (ISSQN/Federais) VALOR LÍQUIDO DA NES-e Total do IBS/CES VALOR LÍQUIDO NFS-e + IBS/ICBS\na R$ 571,00 R$ 5,42 R$ 571,00\n\nINFORMAÇÕES COMPLEMENTARES\n\nInf. Cont.: Trib aprox R$ 76,80 Fed, R$ 0,00 Este R$ 26 + Font\nTotais Aproximados dos Tributos cfe. Lei nº 12,741/2012º [es\n\nrempresorm\n\ntro com.br - 044399 - Tabela: NBS | NBS: 114062000\n«ais: 13.40 Estaduais: 0.00 %; Municipais: 4.59 %;\n\n\n'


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


def test_p3_mei_razao_social_do_prestador_nao_e_o_municipio(monkeypatch):
    nota = _parse(monkeypatch, OCR_PAGINA_3, "dummy_porto_uno_p3.pdf")
    assert nota.prestador.razao_social == "69.042.459 RAFAEL MOTA DOS SANTOS"
    assert nota.prestador.cnpj_cpf == "69042459000154"
    assert nota.tomador.razao_social == "PORTO UNO AGENCIA DE IMOVEIS LTDA"


def test_p5_cabecalho_prestador_com_barra_ruidosa(monkeypatch):
    nota = _parse(monkeypatch, OCR_PAGINA_5, "dummy_porto_uno_p5.pdf")
    assert nota.prestador.razao_social == "CHAVES NA MAO LTDA."
    assert nota.prestador.cnpj_cpf == "43853784000103"
