# -*- coding: utf-8 -*-
"""Scan2026-12-17_083714.pdf (2 páginas, escaneado, sem camada de texto) -
achado real 2026-12-17, cliente Nordeste Tubetes.

Pág. 1 - Nota Fiscal Fatura de Serviços SEM PARAR nº 719045238 (fatura
26254371992), layout `sem_parar_fatura`. Antes da correção:
- Valor dos serviços R$ 228,60 para um TOTAL impresso de R$ 657,30: o OCR leu
  a placa "PDC2I48" como "PDC2I8" e "SJW4B44 | 0742130710" com uma borda "|";
  as duas linhas escaparam e a "soma das placas" cobriu só a 1ª (153,60) +
  Outras Arrec. (75,00). O rótulo do TOTAL saiu "Tor; 657,30 D".
- Prestador CNPJ sentinela ("CNPJ/ME" no lugar de "CNPJ/MF") e logradouro
  "Não informado" ("Av, Dra, Ruth Cardoso, 7221" no recorte do cabeçalho).
- Tomador: logradouro/bairro poluídos pela coluna da direita ("Boa Viagem,
  146 0 Nº da Nota Fiscal: 719045238", "Parque Petropolis Código do Cliente:
  4611706").

Pág. 2 - DANFE-COM (NFCom) da SETE CONNECT nº 25704, layout
`nfcom_sete_connect`. Antes da correção: tomador sentinela ("CNP:
11,474.414/0001-79", vírgula como 1º separador) e discriminação genérica
(linha do item com valores ilegíveis, "Periodo;"/"REFERÊNCIA (ANO/MÊS);").

OCR_PAG1/OCR_PAG2 são o texto REAL do Tesseract que `_extrair_valores` vê em
cada página (verbatim); RECORTE_* são as saídas reais dos recortes dedicados
da fatura Sem Parar nesta página. Anotações manuscritas a caneta ("8850",
"2939", "Veículos adm 090/2.933", "9619 Adm 090/1.933") nunca entram em
campo algum.
"""
from datetime import datetime

import pytest

from src.extractors.pdf_extractor import SPPdfExtractor

OCR_PAG1 = (
    'SEM PARAR INSTITUIÇÃO DE PAGAMENTO LTDA. NOTA FISCAL FATURA DE SERVICOS\n'
    'S E M + a noeana ae Cao Fases 17 18-19 e 26 partes Nº DA FATURA: 26254371992 á\n'
    '\n'
    'CNPJ/ME: 04.088.208/0001-65 - Insc, Municipal nº 6.486.165-1\n'
    '\n'
    'Central de Relacionamento Página 1/3\n'
    "4002 1552 (Capicais e regiões metropol'tanas)\n"
    '0800 015 02 52 (Demais Localidades)\n'
    '\n'
    'EMPRESAS\n'
    '\n'
    'Nome: Nordeste Tubetes Embalagens Ltda Me\n'
    '\n'
    'CNPJ: 11.474.414/0001-79 Nº da Fatura: 26254371992\n'
    '\n'
    'Endereço: Boa Viagem, 146 0 Nº da Nota Fiscal: 719045238\n'
    '\n'
    'Bairro: Parque Petropolis Código do Cliente: 4611706\n'
    '\n'
    'CEP: 42850-000 E-Mail: rodrigomnordestetubetes.com.br\n'
    "Cidade/UF: Dias D'avila - BA CPF/CNPJ: 11.474.414/0001-79\n"
    '\n'
    'Banco/Agência: 341/9658\n'
    '\n'
    'Data de Emissão: 13/11/26\n'
    '\n'
    'Data de Fechamento: 13/11/26\n'
    'Débito em conta corrente\n'
    '\n'
    'Banco Itau\n'
    '\n'
    'Agência: 9658\n'
    '\n'
    'Data de Vencimento: 20/11/26\n'
    'Prev, próx, Faturamento: 13/12/26\n'
    '\n'
    'PAGUE AGORA.\n'
    'É RÁPIDO, SEGURO E EM ATÉ DX.\n'
    '\n'
    'MANTENHA O IPVA DA SUA FROTA EM DIA,\n'
    'SEM PARAR EMPRESAS SEM PARAR A OPERAÇÃO. PAGAR AGORA\n'
    '\n'
    'Aproveite nossas condições especiais e faça a inclusão de novos veículos através do portal Sem Parar Empresas.\n'
    '\n'
    'Acesse: www.sempararempresas.com.br/login\n'
    'Mo Jp sro Ino\n'
    '\n'
    'Extrato de Uso\n'
    'Resumo da sua Fatura\n'
    'Placa Tag Pref, Plano Contratado Passagens Qtd Estacionamento Qtd Estabelecimento Qtd ValePedágio Qtd TOTAL\n'
    'GHFSG48 0746771722 0,00 138600 18 1500D 1 0,00 ) 0,00 0 15360D\n'
    'PDC2I8 0736697948 0,00 21s60D 28 0,00 o 0,00 º 9,90 0 215600\n'
    'SIW4B44 | 0742130710 000 156100 20 57,00 D 4 0,00 O) 0,00 o 213100\n'
    'Adesão Qtd Crédito Qtd Encargos Impostosretidos OutrasArrec. Qtd Outros Serv. Qtd Demais itens VP Qtd\n'
    '0,00 o 0,00 o 09,00 0,00 75,000 1 9,90 o o\n'
    'Tor; 657,30 D\n'
    'Detalhamento de Outras Arrecadações\n'
    'Data Placa Tipo Descrição Valor(R$)\n'
    '1310/26 TAXADESERVICO TAXA DE SERVICO Vencimento: 20/10/2026 | TAXA DE SERVICO 75,00D\n'
    'TOTAL OUTRAS ARRECADAÇÕES 75,00 D\n'
    '\n'
    'Descritivo: GHF5G48 - Plano: PAGAMENTO COM CARGA PROGRAMADA\n'
    'Detalhamento das Estadias em Estacionamentos\n'
    '\n'
    'Data Saída Permanência Local ValorRs)\n'
    '15/10/26 - 13:44:26 15/10/26 - 14:42:18 00h58m52s SHOPPING PARALELA 15,00D\n'
    'TOTAL ESTACIONAMENTO 15,000\n'
    'Detalhamento das Passagens por Pedágios\n'
    'Data Concessionária Praça Cat Valor(R$)\n'
    '15/10/26 BAHIA NORTE BAS39, KM016+000, NORTE, VIA PARAFUSO 1 7700\n'
    '15/10/26 BAHIA NORTE BAS539, KM016+000, SUL, VIA PARAFUSO 1 7700\n'
    '19/10/26 BAHIA NORTE BA539, KM44+100, NORTE, MATA DE SÃO JOÃO 1 7,700\n'
    '19/10/26 3 BAHIA NORTE BAS39, KM44+100, SUL, MATA DE SÃO JOÃO 1 7700\n'
    '24/10/26 o BAHIA NORTE BAS39, KMOOS+000, NORTE, SIMÕES FILHO k 70\n'
    '25/10/26 1 BAHIA NORTE BAS39, KM008+000, SUL, SIMOES FILHO 1 7700\n'
    '26/10/26 1 BAHIA NORTE BAS39, KM016+000, NORTE, VIA PARAFUSO 1 7,700\n'
    '29/10/26 08:39:« BAHIA NORTE BA539, KM016+000, NORTE, VIA PARAFUSO 1 7,700\n'
    '29/10/26 09:23:04 BAHIA NORTE BAS39, KM016+000, SUL, VIA PARAFUSO 1 7700\n'
    '\n'
    'Cuidado com os golpes e fraudes! Contar com nossos canais digitais é a Forma mais Fácil de garantir sua segurança! Por isso, em caso de necessidade de um novo boleto, utilize\n'
    '\n'
    'exclusivamente: portal Sem Parar Empresas e Portal de Negociação! N\n'
    'Ao efetuar o pagamento de um boleto Sem Parar, confira se o beneficiário é SEM PARAR INSTITUIÇÃO DE PAGAMENTOS LTDA, com o CNP) 04.088.208/0001-65. Atenção: Jamais\n'
    'compartilhe suas senhas com terceiros.”\n'
    '\n'
    'Central de Relacionamento SAC 0800 723 2245\n'
    '4002 1552 (Capitais e regiões metropolitanas) SAC (Deficiência auditiva ou de fala) 0800 722 0270\n'
    '0800 015 02 52 (Demais localidades) Ouvidoria 0800 770 0686\n'
    '\n'
    '9021194\n'
    '\n'
)

OCR_PAG2 = (
    '\n'
    'ENDEREÇO:\n'
    'RUA BOA VIAGEM, 146 - 146 C - PARQUE PETROPOLIS\n'
    "Dias d'Avila / BA - 42850000\n"
    '\n'
    'DOCUMENTO AUXILIAR DA NOTA FISCAL FATURA DE SERVIÇOS DE COMUNICAÇÃO ELETRÔNICA\n'
    '\n'
    'SETE CONNECT TECNOLOGIA DA INFORMACAO LTDA\n'
    '\n'
    'CNPJ: 13.060.537/0001-99\n'
    '\n'
    'IE: 82082280\n'
    '\n'
    '| RUA DA MANGUEIRA, SN - SALA 02 - CENTRO\n'
    '\n'
    "| Dias d'Avila - BA - 42850000\n"
    '\n'
    'Telefone: 7136258577 |\n'
    '\n'
    'CLIENTE:\n'
    '\n'
    'NORDESTE TUBETES EMBALAGENS LTDA\n'
    'CNP: 11,474.414/0001-79 IE: 85352601 ro E] NOTA FISOAL FATURA 0000025704\n'
    'ENDEREÇO: prtritE nd\n'
    '\n'
    'DATA DE EMISSÃO: 03/11/2026 às 14:01:30\n'
    '\n'
    'RUA BOA VIAGEM, 146 - 146 C - PARQUE PETROPOLIS\n'
    '\n'
    "Dias d'Avila / BA - 42850000 CHAVE DE ACESSO:\n"
    '\n'
    '2926 1113 0605 3700 0198 6200 1000 0257 0410 2940 4896\n'
    '\n'
    'INFORMAÇÕES: Protocolo de Autorização: 3292600298154486\n'
    'Cod. Assinante: 2369 Contrato: 2369 03/11/2026 às 14:01:31-0300\n'
    'Telefone: 7136446346\n'
    '\n'
    'Periodo; 10/11/2026 à 10/12/2026\n'
    '\n'
    'https://dfe-portal.svr: lê rd dl\n'
    '111% 70001 10000257041029404896&tDAMD;=1\n'
    '\n'
    'REFERÊNCIA (ANO/MÊS); 11/2026 ÁREA DO CONTRIBUINTE:\n'
    'VENCIMENTO: 10/11/2026 | APÓS VENCIMENTO COBRAR MULTA DE R$ 2,20 E JUROS DE R$ 0,04 AO DIA,\n'
    '\n'
    '| TOTAL A PAGAR: R$ 109,99\n'
    'CoD. ITENS croP UN aro V. UNIT. TOTAL PISICOFINS BC.ICMS ALSO V.ICMS V.IBSUF V.CBS\n'
    '\n'
    '0100201 SERVICO COMUNICACAO MULTIMIDIA. 583 UM  SAUOO  R$10999 R$909.99 R$401 R$7S41  2050%  R$1540  R$OM  R$099\n'
    '\n'
    'FUNTTEL\n'
    '\n'
    'IMPOSTO E CONTAIE RE BENS E SERVIÇOS (BS E CBS)\n'
    '\n'
    'Aliquota IBS UF Redução Aliquota IS UF Aliquota Etotiva IBS Valor Ditarido IBS UF Vale t8s\n'
    'Ed n\n'
    '01 Ê É :\n'
    'Base de Cálculo I8S e CBS dad\n'
    'R$109,99 Aliquota CBS Redução Aliquota CBS Nliquota Efetiva CBS Valor Diferido CBS Valor CBS\n'
    '0,90% . . id R$0,99\n'
    '\n'
    'INFORMAÇÕES COMPLEMENTARES\n'
    '\n'
    '= Documento emitido por empresa optante pelo Simples Nacional. - Nao gera direito a Credito Fiscal de ICMS, ISS e IPI conforme Lei Complementar 123/2006.\n'
    '\n'
    'Nº IDENTIFICADOR DE\n'
    '\n'
    'RR\n'
    '\n'
    '03399.06661 40600.000000 32835.901011 4 16260000010999\n'
    '\n'
    'REA DO CONTRIBUINTE E DETERMINAÇÕES DA ANATEL\n'
    'CÓDIGO DE BARRAS PIX\n'
    ': %\n'
)

# Saídas REAIS de `_ocr_cabecalho_sem_parar` / `_ocr_nome_cliente_sem_parar`
# na pág. 1 (300 dpi, psm 6).
RECORTE_CABECALHO = (
    'SEM PARAR INSTITUIÇÃO DE PAGAMENTO LTDA. NOT,\n'
    'Av, Dra, Ruth Cardoso, 7221, Andares 17, 18, 19 e 26 parte - o\n'
    '05425-902 - Pinheiros - São Paulo/SP Nº D,\n'
    'CNPJ/ME: 04.088.208/0001-65 - Insc, Municipal nº 6.486.165-1\n'
)
RECORTE_NOME = 'Nordeste Tubetes Embalagens Ltda Me'

MANUSCRITOS = ("8850", "2939", "2.933", "1.933", "9619", "090")


def _parse(monkeypatch, tmp_path, texto, cabecalho=RECORTE_CABECALHO, nome=RECORTE_NOME):
    caminho = tmp_path / "Scan2026-12-17_083714.pdf"
    caminho.write_bytes(b"%PDF-1.4")
    monkeypatch.setattr("src.extractors.pdf_extractor.extract_text", lambda path: "")
    monkeypatch.setattr(SPPdfExtractor, "_extract_via_ocr", lambda self: texto)
    monkeypatch.setattr(SPPdfExtractor, "_ocr_cabecalho_sem_parar", lambda self: cabecalho)
    monkeypatch.setattr(SPPdfExtractor, "_ocr_nome_cliente_sem_parar", lambda self: nome)
    notas = SPPdfExtractor(str(caminho)).parse_multiple()
    assert len(notas) == 1
    return notas[0]


@pytest.fixture
def sem_parar(monkeypatch, tmp_path):
    return _parse(monkeypatch, tmp_path, OCR_PAG1)


@pytest.fixture
def nfcom(monkeypatch, tmp_path):
    return _parse(monkeypatch, tmp_path, OCR_PAG2)


def _campos_texto(n):
    ents = [n.prestador, n.tomador]
    out = [n.numero, n.codigo_verificacao or '', n.discriminacao or '']
    for e in ents:
        out += [e.cnpj_cpf, e.razao_social, e.inscricao_municipal or '',
                e.endereco.logradouro, e.endereco.numero, e.endereco.complemento or '',
                e.endereco.bairro, e.endereco.cep]
    return out


# ============================================================ pág. 1 - Sem Parar

def test_sem_parar_ocr_real_traz_os_defeitos():
    assert "Tor; 657,30 D" in OCR_PAG1
    assert "PDC2I8 0736697948" in OCR_PAG1
    assert "SIW4B44 | 0742130710" in OCR_PAG1
    assert "CNPJ/ME: 04.088.208/0001-65" in OCR_PAG1


def test_sem_parar_valor_e_o_total_da_fatura(sem_parar):
    """153,60 + 215,60 + 213,10 (coluna TOTAL das 3 placas) + 75,00 (Outras
    Arrec.) = 657,30 = TOTAL impresso ("Tor; 657,30 D")."""
    v = sem_parar.valores
    assert v.valor_servicos == pytest.approx(657.30)
    assert v.valor_liquido_nfse == pytest.approx(657.30)
    assert (v.base_calculo, v.aliquota, v.valor_iss, v.valor_deducoes) == (0.0, 0.0, 0.0, 0.0)
    assert (v.valor_pis, v.valor_cofins, v.valor_ir, v.valor_csll, v.valor_inss) == (0.0,) * 5
    assert v.iss_retido is False
    assert any("R$ 657,30" in a and "TOTAL" in a for a in sem_parar.avisos)


def test_sem_parar_soma_parcial_de_placas_nunca_vira_valor(monkeypatch, tmp_path):
    """Sem o TOTAL legível, a soma das placas só vale cobrindo TODAS as linhas
    com tag - aqui 2 das 3 escapam do casamento: 0,00 + aviso, nunca 228,60."""
    n = _parse(monkeypatch, tmp_path, OCR_PAG1.replace("Tor; 657,30 D", "Tor; 6S7,3O D"))
    assert n.valores.valor_servicos == 0.0
    assert any("ZERADO" in a for a in n.avisos)


def test_sem_parar_total_degradado_que_nao_bate_com_placas_e_recusado(monkeypatch, tmp_path):
    n = _parse(monkeypatch, tmp_path, OCR_PAG1.replace("Tor; 657,30 D", "Tor; 667,30 D"))
    assert n.valores.valor_servicos == 0.0


def test_sem_parar_numero_datas_discriminacao(sem_parar):
    assert sem_parar.numero == "719045238"
    assert sem_parar.data_emissao.date() == datetime(2026, 11, 13).date()
    assert sem_parar.competencia.date() == datetime(2026, 11, 1).date()
    assert sem_parar.codigo_verificacao == "XXXX-XXXX"   # a fatura não imprime código
    assert sem_parar.discriminacao == (
        "Nota Fiscal Fatura de Serviços Sem Parar - Fatura nº 26254371992")
    assert sem_parar.servico_codigo == "03115"


def test_sem_parar_prestador(sem_parar):
    p = sem_parar.prestador
    assert p.cnpj_cpf == "04088208000165"
    assert p.razao_social == "SEM PARAR INSTITUIÇÃO DE PAGAMENTO LTDA"
    assert p.inscricao_municipal == "6.486.165-1"
    e = p.endereco
    assert (e.logradouro, e.numero, e.complemento, e.bairro, e.cep) == (
        "Av. Dra. Ruth Cardoso", "7221", "Andares 17, 18, 19 e 26 parte", "Pinheiros", "05425902")
    assert (e.codigo_municipio, e.uf) == ("3550308", "SP")


def test_sem_parar_tomador(sem_parar):
    t = sem_parar.tomador
    assert t.cnpj_cpf == "11474414000179"
    assert t.razao_social == "Nordeste Tubetes Embalagens Ltda Me"
    e = t.endereco
    assert (e.logradouro, e.numero, e.bairro, e.cep) == (
        "Boa Viagem", "146 0", "Parque Petropolis", "42850000")
    assert (e.codigo_municipio, e.uf) == ("2910057", "BA")


def test_sem_parar_sem_aviso_de_entidade_nao_identificada(sem_parar):
    assert not any("não identificados" in a for a in sem_parar.avisos)


def test_sem_parar_manuscritos_fora_dos_campos(sem_parar):
    for campo in _campos_texto(sem_parar):
        for anot in MANUSCRITOS:
            assert anot not in campo, (anot, campo)


# ======================================================= pág. 2 - NFCom Sete Connect

def test_nfcom_ocr_real_traz_o_cnpj_com_virgula():
    assert "CNP: 11,474.414/0001-79" in OCR_PAG2
    assert "Periodo; 10/11/2026" in OCR_PAG2


def test_nfcom_tomador(nfcom):
    t = nfcom.tomador
    assert t.cnpj_cpf == "11474414000179"
    assert t.razao_social == "NORDESTE TUBETES EMBALAGENS LTDA"
    e = t.endereco
    assert (e.logradouro, e.numero, e.complemento, e.bairro, e.cep) == (
        "RUA BOA VIAGEM", "146", "146 C", "PARQUE PETROPOLIS", "42850000")
    assert (e.codigo_municipio, e.uf) == ("2910057", "BA")
    assert t.telefone == "7136446346"
    assert not any("tomador" in a.lower() and "não identificados" in a for a in nfcom.avisos)


def test_nfcom_prestador(nfcom):
    p = nfcom.prestador
    assert p.cnpj_cpf == "13060537000199"
    assert p.razao_social == "SETE CONNECT TECNOLOGIA DA INFORMACAO LTDA"
    e = p.endereco
    assert (e.logradouro, e.numero, e.complemento, e.bairro, e.cep) == (
        "RUA DA MANGUEIRA", "SN", "SALA 02", "CENTRO", "42850000")
    assert (e.codigo_municipio, e.uf) == ("2910057", "BA")
    assert p.telefone == "7136258577"


def test_nfcom_numero_datas_e_chave(nfcom):
    assert nfcom.numero == "25704"
    assert nfcom.data_emissao == datetime(2026, 11, 3, 14, 1, 30)
    assert nfcom.competencia.date() == datetime(2026, 11, 1).date()
    # Impresso "...0199 6200..."; o OCR leu "0198" e a chave é reparada pelo
    # CNPJ fixo do emitente e confirmada pelo DV.
    assert nfcom.codigo_verificacao == "29261113060537000199620010000257041029404896"


def test_nfcom_valores(nfcom):
    v = nfcom.valores
    assert v.valor_servicos == pytest.approx(109.99)
    assert v.valor_liquido_nfse == pytest.approx(109.99)
    assert (v.base_calculo, v.aliquota, v.valor_iss) == (0.0, 0.0, 0.0)
    assert (v.valor_pis, v.valor_cofins, v.valor_ir, v.valor_csll, v.valor_inss) == (0.0,) * 5
    assert v.iss_retido is False


def test_nfcom_discriminacao_simples_e_item(nfcom):
    assert nfcom.discriminacao == (
        "SERVICO COMUNICACAO MULTIMIDIA - Período: 10/11/2026 à 10/12/2026 - Referência: 11/2026")
    assert nfcom.optante_simples_nacional is True
    assert nfcom.servico_codigo == "0000"


def test_nfcom_valores_ilegiveis_do_item_nao_entram_na_conferencia():
    lidos = SPPdfExtractor._valores_conferencia_nfcom_sete_connect(OCR_PAG2)
    assert lidos["TOTAL A PAGAR"] == pytest.approx(109.99)
    assert lidos["TOTAL dos itens"] == 0.0


def test_nfcom_manuscritos_fora_dos_campos(nfcom):
    for campo in _campos_texto(nfcom):
        for anot in MANUSCRITOS:
            assert anot not in campo, (anot, campo)
