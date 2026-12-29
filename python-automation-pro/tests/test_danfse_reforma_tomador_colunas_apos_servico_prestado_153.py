# -*- coding: utf-8 -*-
r"""DANFSe v2.0 (LAYOUT_NACIONAL_REFORMA) DIGITAL, "NFS-e MEI" — Dias D'Ávila/BA.
Nota real nº 153 (DPS 69/série 70000), JANE SILVA DE JESUS (MEI, CNPJ
48.602.921/0001-50) -> DELTALINE SERVICOS LTDA. (CNPJ 01.813.680/0001-25,
Salvador/BA, IBGE 2927408, CEP 40.330-533), R$ 145,00
("2026.11.30 - NFS 153 - JANE SILVA DE JESUS.pdf", arquivo real do usuário).

`RAW_DIGITAL` é o retorno REAL e verbatim de `extract_text()` (pdfminer) no
PDF original, via `repr()`.

Defeito 1 (tomador): saía com CNPJ sentinela 00000000000000, sem
Município/UF/CEP (o transformer completava com São Paulo/SP 3550308, CEP
00000000) e com o aviso "Dados do tomador não identificados" — razão social
e endereço já saíam certos.

Causa-raiz: ordem de leitura do pdfminer nesta nota. Depois de "TOMADOR /
ADQUIRENTE" vêm só "Nome / Nome Empresarial" e "Endereço"; em seguida o
título "SERVIÇO PRESTADO" (+ "Tinturaria e lavanderia.") e SÓ DEPOIS as
colunas do tomador ("CNPJ / CPF / NIF", "Indicador Municipal", "Telefone",
"Município / Sigla UF", "E-mail", "Código IBGE / CEP"), antes de
"DESTINATÁRIO DA OPERAÇÃO NÃO IDENTIFICADO". `_extrair_entidade_nacional_reforma`
encerrava o bloco do tomador em "SERVIÇO PRESTADO" e perdia essas colunas.

Defeito 2 (incidência, mesma nota): Dias D'Ávila/BA (IBGE 2910057) não
constava na tabela IBGE do conversor — a incidência saía 2910057 mas com o
aviso "não consta na tabela IBGE ... não confirmado".

O texto do pdfplumber (sem espaços entre as palavras) NÃO é o que o
extrator lê — o pdfminer devolve o texto com espaços, como abaixo."""
import os

from src.extractors.pdf_extractor import SPPdfExtractor, LAYOUT_NACIONAL_REFORMA
from src.transformers.abrasf_transformer import Abrasf201Transformer

RAW_DIGITAL = "DANFSe v2.0\nDocumento Auxiliar da NFS-e\n\nMunicípio: Dias D'Ávila - BA\nAmbiente Gerador: 2\nTipo de Ambiente: 1\n\nCHAVE DE ACESSO DA NFS-e\n29100572248602921000150000000000015326119866255793\n\nNÚMERO DA NFS-e\n153\n\nNÚMERO DA DPS\n69\n\nEMITENTE DA NFS-e\nPrestador\n\nPRESTADOR / FORNECEDOR\n\nNome / Nome Empresarial\n48.602.921 JANE SILVA DE JESUS\n\nCOMPETÊNCIA DA NFS-e\n30/11/2026\n\nSÉRIE DA DPS\n70000\n\nSITUAÇÃO DA NFS-e\nNFS-e MEI\n\nCNPJ / CPF / NIF\n48.602.921/0001-50\n\nEndereço\n10A RUA RUA TIRADENTES, 456, SANTA HELENA\n\nSimples Nacional na Data de Competência\nOptante - Microempreendedor Individua...\n\nRegime de Apuração Tributária pelo SN\n-\n\nDATA E HORA DA EMISSÃO DA NFS-e\n30/11/2026 18:12:59\n\nDATA E HORA DA EMISSÃO DA DPS\n30/11/2026 18:12:58\n\nFINALIDADE\n-\n\nIndicador Municipal (Inscrição)\n-\n\nMunicípio / Sigla UF\nDias D'Ávila / BA\n\nE-mail\njanee35.jsdj@gmail.com\n\nA autenticidade desta NFS-e pode ser verificada\npela leitura deste código QR ou pela consulta da\nchave de acesso no portal nacional da NFS-e\n\nTelefone\n(71) 98343-3007\n\nCódigo IBGE / CEP\n29.10057 / 42.850-000\n\nTOMADOR / ADQUIRENTE\n\nNome / Nome Empresarial\nDELTALINE SERVICOS LTDA.\n\nEndereço\nCAMBORIU, 39, IAPI\n\nSERVIÇO PRESTADO\n\nTinturaria e lavanderia.\n\nCNPJ / CPF / NIF\n01.813.680/0001-25\n\nIndicador Municipal (Inscrição)\n-\n\nTelefone\n-\n\nMunicípio / Sigla UF\nSalvador / BA\n\nE-mail\n-\n\nCódigo IBGE / CEP\n29.27408 / 40.330-533\n\nDESTINATÁRIO DA OPERAÇÃO NÃO IDENTIFICADO NA NFS-e\nINTERMEDIÁRIO DA OPERAÇÃO NÃO IDENTIFICADO NA NFS-e\n\nCódigo de Tributação Nacional/Municipal\n14.10.01 / -\n\nCódigo da NBS\n1.2601.90.00\n\nLocal da Prestação / Sigla UF / País\nDias D'Ávila / BA / -\n\nDescrição do Serviço\nLavagem e higienização de roupas e uniformes.\n\nTRIBUTAÇÃO MUNICIPAL (ISSQN)\n\nTipo de Tributação do ISSQN\nOperação Tributável\n\nMunicípio / Sigla UF / País de Incidência do ISSQN\nDias D'Ávila / BA / -\n\nBC ISSQN\n-\n\nTRIBUTAÇÃO FEDERAL (EXCETO CBS)\n\nPIS - Débito Apuração Própria\n-\n\nTRIBUTAÇÃO IBS/CBS\n\nAlíquota Aplicada\n-\n\nIRRF\n-\n\nCOFINS - Débito Apuração Própria\n-\n\nCST / cClassTrib\n- / -\n\nRetenção do ISSQN\nNão Retido\n\nContribuição Previdenciária - Retida\n-\n\nDescrição Contrib. Sociais - Retidas\n-\n\nISSQN Apurado\n-\n\nContribuições Sociais - Retidas\n-\n\nIndicador de Operação / Código IBGE Incidência / Município Incidência / Sigla UF\n- / - / - / -\n\nExclusões e Reduções da Base de Cálculo\nR$ 0,00\n\nBase de Cálculo Após Exclusões e Reduções\n-\n\nRed. Alíquota IBS / Red. Alíquota CBS\n- / - / -\n\nAlíq. Efetiva Municipal - IBS\n-\n\nValor Total Apurado - IBS\n-\n\nVALOR TOTAL DA NFS-e\n\nValor Apurado Municipal - IBS\n-\n\nAlíquota - CBS\n-\n\nVALOR DA OPERAÇÃO / SERVIÇO\nR$ 145,00\n\nTotal das Retenções (ISSQN / Federais)\n-\n\nVALOR LÍQUIDO DA NFS-e\nR$ 145,00\n\nINFORMAÇÕES COMPLEMENTARES\n\nAlíq. Efetiva Estadual - IBS\n-\n\nAlíquota Efetiva - CBS\n-\n\nDesconto Incondicionado\n-\n\nTotal do IBS/CBS\nR$ 0,00\n\nAlíquota - IBS UF / IBS Mun\n- / -\n\nValor Apurado Estadual - IBS\n-\n\nValor Total Apurado - CBS\n-\n\nDesconto Condicionado\n-\n\nVALOR LÍQUIDO DA NFS-e + IBS/CBS\nR$ 0,00\n\nTotais aproximados dos Tributos cfe. Lei n° 12.741/2012: Federais: -; Estaduais: -; Municipais: -;\n\nDATA CIENTIFICAÇÃO:\n\nIDENTIFICAÇÃO E ASSINATURA\n\nN° NFS-e / CHAVE NFS-e\n153 / 29100572248602921000150000000000015326119866255793\n\n\x0c"


def _parse(monkeypatch, raw=RAW_DIGITAL, nome="dummy_nf153_jane_deltaline.pdf"):
    caminho = f"tests/{nome}"
    os.makedirs("tests", exist_ok=True)
    with open(caminho, "wb") as f:
        f.write(b"%PDF-1.4")
    monkeypatch.setattr("src.extractors.pdf_extractor.extract_text", lambda path: raw)
    try:
        notas = SPPdfExtractor(caminho).parse_multiple()
    finally:
        if os.path.exists(caminho):
            os.remove(caminho)
    assert len(notas) == 1
    return notas[0]


def test_layout_detectado_e_reforma():
    ex = SPPdfExtractor("x.pdf")
    ex.raw_text = RAW_DIGITAL
    assert ex._detect_layout() == LAYOUT_NACIONAL_REFORMA


def test_tomador_cnpj_municipio_uf_cep(monkeypatch):
    tm = _parse(monkeypatch).tomador
    assert tm.cnpj_cpf == "01813680000125"
    e = tm.endereco
    assert e.codigo_municipio == "2927408"
    assert e.municipio == "Salvador"
    assert e.uf == "BA"
    assert e.cep == "40330533"


def test_tomador_razao_e_endereco_inalterados(monkeypatch):
    tm = _parse(monkeypatch).tomador
    assert tm.razao_social == "DELTALINE SERVICOS LTDA."
    e = tm.endereco
    assert (e.logradouro, e.numero, e.bairro) == ("CAMBORIU", "39", "IAPI")
    # Telefone, e-mail e Indicador Municipal impressos como "-": nada inventado.
    assert not tm.telefone
    assert not tm.email
    assert not tm.inscricao_municipal


def test_aviso_tomador_nao_identificado_some(monkeypatch):
    nota = _parse(monkeypatch)
    assert "Dados do tomador não identificados" not in nota.avisos


def test_prestador_nao_e_afetado(monkeypatch):
    p = _parse(monkeypatch).prestador
    assert p.cnpj_cpf == "48602921000150"
    assert p.telefone == "(71) 98343-3007"
    assert p.email == "janee35.jsdj@gmail.com"
    e = p.endereco
    assert e.codigo_municipio == "2910057"
    assert e.uf == "BA"
    assert e.cep == "42850000"


def test_xml_tomador(monkeypatch):
    xml = Abrasf201Transformer().transform(_parse(monkeypatch))
    tom = xml.split("<Tomador>")[1].split("</Tomador>")[0]
    assert "<Cnpj>01813680000125</Cnpj>" in tom
    assert "<CodigoMunicipio>2927408</CodigoMunicipio>" in tom
    assert "<Uf>BA</Uf>" in tom
    assert "<Cep>40330533</Cep>" in tom
    assert "3550308" not in tom


def test_incidencia_dias_davila_confirmada_sem_aviso(monkeypatch):
    """Dias D'Ávila/BA (IBGE 2910057, conferido na API do IBGE
    municipios/2910057 -> "Dias d'Ávila", BA) já está na tabela do
    conversor; o apóstrofo impedia o casamento na checagem da incidência."""
    nota = _parse(monkeypatch)
    xml = Abrasf201Transformer().transform(nota)
    assert "<MunicipioIncidencia>2910057</MunicipioIncidencia>" in xml
    assert not any("Município de incidência do ISSQN" in a for a in nota.avisos)
    assert not any("não consta" in a for a in nota.avisos)
