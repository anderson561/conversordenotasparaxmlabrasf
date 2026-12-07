# -*- coding: utf-8 -*-
"""NFS-e MUNICIPAL de Fortaleza/CE ESCANEADA - notas nº 1622 e 6386.

MEDISERVICE OPERADORA DE PLANOS DE SAUDE S.A. (sucursal Fortaleza, CNPJ
57.746.455/0014-92) -> SINDICATO DOS DELEGADOS DE CARREIRA DO ESTADO (CNPJ
73.393.696/0001-37, Salvador/BA), R$ 2.017,20, ISS 2% = R$ 40,34 não retido.
PDFs só imagem (doc01600420260616140936.pdf / doc01735420260813143133.pdf).

Antes: a página caía em `fortaleza_ce` com a leitura de página inteira, que
perde CNPJs, grade de valores, data e código de verificação (bordas e fundo
cinza das células) -> prestador/tomador sentinela (tomador "(=) Valor do ISS
R$ ..."), ValorServicos 0, alíquota 0, item 3115, código faltando e, na 6386,
a data da conversão como emissão.

Os textos abaixo são a saída REAL de `_ocr_page` na branch para as duas
páginas: releitura sem as bordas da grade (zoom 4) + linhas sintéticas
`FORTMUN_AUX<n>|campo|valor` das leituras auxiliares (zoom 3 e 5). Na 6386 a
leitura principal lê o código "413680528" e a chave com um "2" espúrio à
esquerda - o voto + a chave de acesso resolvem para o impresso "113680528".
"""
import os

from src.extractors.pdf_extractor import LAYOUT_FORTALEZA, SPPdfExtractor

OCR_TEXT_NF1622 = 'FORTMUN_LEITURA_SEM_GRADE\n? |\n“ rorculdia PREFEITURA MUNICIPAL DE FORTALEZA "Número da\nas\nÉ prestiTURA SECRETARIA MUNICIPAL DAS FINANÇAS NFS-e\nE A\nmac NOTA FISCAL DE SERVIÇO ELETRÔNICA - NFS-e 1622\nData e Hora da Emissão 19/05/2026 14:30:30 Competência 05/2026 Código de Verificação 640570747\nNumero do RPS 54978285606 No. NFS-e substituida Locat da Prestação FORTALEZA - CE\nChave de Acesso 23044001257746455001492000000000162226050640570746\n| DADOS DO PRESTADOR DE SERVIÇOS\nRazão Social/Nome - MEDISERVICE OPERADORA DE PLANOS DE SAUDE S.A.\nNome Fantasia SUCURSAL FORTALEZA, CE\nCPF/CNPJ |57.746.455/0014-92 | Insc Municipal [1100514-9 | Município [FORTALEZA - CE\nEndereço e CEP | AV WASHINGTON SOARES,3653 - EDSON QUEIROZ CEP:60.811-341\nComplemento SALA 1001, TORRE 1 | Telefone ensi 66-4805 |E-mail| dependencia o bradescoseguros.co\nDADOS DO TOMADOR DE SERVIÇOS | |\nRazão Social/Nome | SINDICATO DOS DELEGADOS DE CARREIRA DO ESTADO\nCPF/CNPJ |73.393.696/0001-37 | Inscrição Municipal | | Municipio | SALVADOR - BA\nEndereço e CEP - Rua Rua Direita da Piedade, 11, 11 - Barris CEP: 40.070-190\nComplemento | Telefone | | E-mail | administrativo O adpeb.com.br\nDISCRIMINAÇÃO DOS SERVIÇOS\nServ de Operacao de Planos Odontologicos 6 2026.\nCÓDIGO DE ATIVIDADE CNAE | o\n4.22 / 655020001 - PLANOS DE SAUDE\nDETALHAMENTO ESPECÍFICO-DA CONSTRUÇÃO CIVIL |\nCódigo da Obra | | Código ART |\nTRIBUTOS FEDERAIS NÃO RETIDOS | TRIBUTOS FEDERAIS RETIDOS |\nPIS | 0,00 | COFINS [9.00 IR(R$) | 0,00 | INSS(R$) [9.00 | CSRF(R$) | 0,00\n| Detalhamento de Valores - Prestador dos Serviços Cálculo do ISSQN |\nValor dos Serviços R$ 2.017,20 Natureza Operação Valor dos Serviços R$ 2.017,20\n(-) Desconto incondicionado 1-Tributação no Município :.) Deduções Permitidas em Lei\n(-) Desconto Condicionado Regime especial Tributação  (-) Desconto Incondicionado\n(-) Retenções Federais 0,00 0-Nenhum Base de Cálcuto 2.017,20\nOutras Retenções Opção Simples Nacional (X) Alíquota % 2,00\n(-) ISS Retido 0,00 2 - Não ISS a reter (D Sim (X) Não\nIncentivador Cultural\n(=) Valor Liquido R$ 2.017,20 = E (=) Valor do ISS R$ 40,34\n2- Não\nValor |BS Municipal R$ Ê valor IBS Estadual R$ | - | vaior CBS R$ -\n1- Uma via desta Nota Fiscal será enviada através do e-mail tomecido pelo Tomador dos Serviços, no sítio hilp:/fiss fortaleza.ce gov.br E\n2- A autenticidade desta Nola Fiscal poderá ser validada no site hitp:/Ãss fortaleza.ce gov.br/, com a utilização do Código de Verificação.\nAvisos\nFORTMUN_AUX1|numero|1622\nFORTMUN_AUX1|emissao|19/05/2026 14:30:30\nFORTMUN_AUX1|competencia|05/2026\nFORTMUN_AUX1|codigo|640570747\nFORTMUN_AUX1|chave|23044001257746455001492000000000162226050640570746\nFORTMUN_AUX1|p_razao|MEDISERVICE OPERADORA DE PLANOS DE SAUDE S.A.\nFORTMUN_AUX1|p_cnpj|57746455001492\nFORTMUN_AUX1|p_im|11005149\nFORTMUN_AUX1|p_municipio|FORTALEZA - CE\nFORTMUN_AUX1|p_endereco|AV WASHINGTON SOARES,3663 - EDSON QUEIROZ CEP:60.811-341\nFORTMUN_AUX1|p_complemento|SALA 1001, TORRE 1\nFORTMUN_AUX1|p_email|dependenciao@bradescoseguros.co\nFORTMUN_AUX1|t_razao|SINDICATO DOS DELEGADOS DE CARREIRA DO ESTADO\nFORTMUN_AUX1|t_cnpj|73393696000137\nFORTMUN_AUX1|t_municipio|SALVADOR - BA\nFORTMUN_AUX1|t_endereco|Rua Rua Direita da Piedade, 11, 11 - Barris CEP: 40.070-190\nFORTMUN_AUX1|t_email|administrativo@adpeb.com.br\nFORTMUN_AUX1|discriminacao|Serv de Operacao de Planos Odontologicos 6 2026.\nFORTMUN_AUX1|atividade|4.22|655020001|PLANOS DE SAUDE\nFORTMUN_AUX1|pis|0,00\nFORTMUN_AUX1|cofins|0,00\nFORTMUN_AUX1|ir|0,00\nFORTMUN_AUX1|csrf|0,00\nFORTMUN_AUX1|servicos|2.017,20\nFORTMUN_AUX1|ret_federais|0,00\nFORTMUN_AUX1|base|2.017,20\nFORTMUN_AUX1|liquido|2.017,20\nFORTMUN_AUX1|iss_retido|0,00\nFORTMUN_AUX1|aliquota|2,00\nFORTMUN_AUX1|iss_reter|N\nFORTMUN_AUX1|simples|N\nFORTMUN_AUX1|regime|0\nFORTMUN_AUX2|numero|1622\nFORTMUN_AUX2|emissao|19/05/2026 14:30:30\nFORTMUN_AUX2|competencia|05/2026\nFORTMUN_AUX2|codigo|640570747\nFORTMUN_AUX2|chave|23044001257746455001492000000000162226050640570746\nFORTMUN_AUX2|p_razao|MEDISERVICE OPERADORA DE PLANOS DE SAUDE S.A.\nFORTMUN_AUX2|p_cnpj|57746455001492\nFORTMUN_AUX2|p_im|11005149\nFORTMUN_AUX2|p_municipio|JFORTALEZA - CE\nFORTMUN_AUX2|p_endereco|AV WASHINGTON SOARES,3663 - EDSON QUEIROZ CEP:60.811-341\nFORTMUN_AUX2|p_complemento|SALA 1001, TORRE 1\nFORTMUN_AUX2|p_email|dependencia@bradescoseguros.co\nFORTMUN_AUX2|t_razao|SINDICATO DOS DELEGADOS DE CARREIRA DO ESTADO\nFORTMUN_AUX2|t_cnpj|73393696000137\nFORTMUN_AUX2|t_municipio|SALVADOR - BA\nFORTMUN_AUX2|t_endereco|Rua Rua Direita da Piedade, 11, 11 - Barris CEP: 40.070-190\nFORTMUN_AUX2|t_email|administrativo@adpeb.com.br\nFORTMUN_AUX2|discriminacao|Serv de Operacao de Planos Odontologicos 6 2026.\nFORTMUN_AUX2|atividade|4.22|655020001|PLANOS DE SAUDE\nFORTMUN_AUX2|pis|0,00\nFORTMUN_AUX2|cofins|0,00\nFORTMUN_AUX2|ir|0,00\nFORTMUN_AUX2|servicos|2.017,20\nFORTMUN_AUX2|ret_federais|0,00\nFORTMUN_AUX2|base|2.017,20\nFORTMUN_AUX2|liquido|2.017,20\nFORTMUN_AUX2|iss_retido|0,00\nFORTMUN_AUX2|aliquota|2,00\nFORTMUN_AUX2|iss_reter|N\nFORTMUN_AUX2|regime|0\n'

OCR_TEXT_NF6386 = 'FORTMUN_LEITURA_SEM_GRADE\nLo L - LDLLLlD-EEAR —— — — E\nr o ES == E ee ————  EPP?SSS<ÉCQ ?ÉUhDR te ———\nae | ; ns\ny , Fortaleza PREFEITURA MUNICIPAL DE FORTALEZA | Número da\nVá 44 eresITURA SECRETARIA MUNICIPAL DAS FINANÇAS NFS-e\nio | NOTA FISCAL DE SERVIÇO ELETRÔNICA - NFS-e | 6386\nData e Hora da Emissão | 17/06/2026 19:14:30 | Competência | 06/2026 | Código de Verificação | 413680528\n[ Número do RPS 56345585606 | No. NFSe substituida | | Locatda Prestação | FORTALEZA - CE\nChave de Acesso | 220440012577464550014920000000006386260601 13680522\nDADOS DO PRESTADOR DE SERVIÇOS | D\n| Razão Social/Nome | MEDISERVICE OPERADORA DE PLANOS DE SAUDE S.A.\n[Nome Fantasia | SUCURSAL FORTALEZA, CE\n* CPF/CNPJ |57.749.455/0014-92 | Insc Municipal |1100514-9 | Municipio FORTALEZA - CE\n| Endereço e CEP | AV WASHINGTON SOARES,3663 - EDSON QUEIROZ CEP:60.811-341\n| Complemento | SALA 1001, TORRE 1 | Telefone |(21)3166-4805 |E-mai! dependencia O bradescoseguros.co\nE DADOS DO TOMADOR DE SERVIÇOS 4\nRazão Social/Nome | SINDICATO DOS DELEGADOS DE CARREIRA DO ESTADO\n| CPF/CNPJ [73.393.696/0001-37 | Inscrição Municipal | | Municipio | SALVADOR - BA a\n" Endereço e CEP | Rua Rua Direita da Piedade, 11, 11- Barris CEP: 40.070-190\n| Complemento | | Telefone | | E-mail | administrativo & adpeb.com.br q\nDISCRIMINAÇÃO DOS SERVIÇOS | JJ\n“Serv de Operacao de Planos Odontologicos 7 2026.\n| CÓDIGO DE ATIVIDADE CNAE o\n4.22 / 655020001 - PLANOS DE SAUDE\nDETALHAMENTO ESPECÍFICO DA CONSTRUÇÃO CIVIL Co\nCódigo da Obra | | Código ART |\nTRIBUTOS FEDERAIS NÃO RETIDOS | TRIBUTOS FEDERAIS RETIDOS =»\nPIS [0.00 | COFINS [0.00 | IR(RS) [0.00 | INSS(R$) [0.00 | CSRF(R$) | 0,00\nDetalhamento de Valores - Prestador dos Serviços | Cálculo do ISSQN |\nVator dos Serviços R$ | 2.017,20 | Natureza Operação Valor dos Serviços R$ | 2.017,20\n3 Desconto Incondicionado 4-Tributação no Município (-) Deduções Permitidas em Lei *\n|. Desconto Condicionado Regime especial Tributação (-) Desconto Incondicionado\nEm Retenções Federais 0,00 0-Nenhum Base de Cálculo 2.017,20\n“Outras Retenções Opção Simples Nacional (X) Aliquota “e 2,00\n(-) 188 Retido 0,00 2- Não ISS a reter () Sim (X) Não\n[o incentivador Cuitural\n(=; Valor Liquido R$ 2.017,20 — — (=) Valor do ISS R$ 40,34\n2 - Não |\nVator IBS Municipal R$ | - | Valor IBS Estadual R$ | ã | Valor CBS R$ | .\n| 1- Uma via desta Nota Fiscal será enviada alravés do e-mail formecido pelo Tomador dos Serviços, no sitio hitp\'Ãss fontaiaz=.ce gov.br\n2- À autenticidade desta Nota Fiscal poderá ser validada no site hiipi/Ãss fortaleza ce gov. br/, com a utilização do Código de Verificação\n| Avisos |\nFORTMUN_AUX1|numero|6386\nFORTMUN_AUX1|emissao|17/06/2026 19:14:30\nFORTMUN_AUX1|codigo|113680528\nFORTMUN_AUX1|chave|230440012577464550014920000000006386260601136805224\nFORTMUN_AUX1|p_razao|MEDISERVICE OPERADORA DE PLANOS DE SAUDE S.A.\nFORTMUN_AUX1|p_cnpj|57746455001492\nFORTMUN_AUX1|p_im|11005149\nFORTMUN_AUX1|p_municipio|FORTALEZA - CE\nFORTMUN_AUX1|p_endereco|AV WASHINGTON SOARES,3663 - EDSON QUEIROZ CEP:60.811-341\nFORTMUN_AUX1|p_complemento|SALA 1001, TORRE 1\nFORTMUN_AUX1|p_email|dependencia@bradescoseguros.co\nFORTMUN_AUX1|t_razao|SINDICATO DOS DELEGADOS DE CARREIRA DO ESTADO\nFORTMUN_AUX1|t_municipio|SALVADOR - BA\nFORTMUN_AUX1|t_endereco|Rua Rua Direita da Piedade, 11, 11 - Barris CEP: 40.070-190\nFORTMUN_AUX1|discriminacao|Serv de Operacao de Planos Odontologicos 7 2026.\nFORTMUN_AUX1|atividade|4.22|655020001|PLANOS DE SAUDE\nFORTMUN_AUX1|servicos|2.017,20\nFORTMUN_AUX1|ret_federais|0,00\nFORTMUN_AUX1|base|2.017,20\nFORTMUN_AUX1|iss|40,34\nFORTMUN_AUX1|liquido|2.017,20\nFORTMUN_AUX1|iss_retido|0,00\nFORTMUN_AUX1|aliquota|2,00\nFORTMUN_AUX1|iss_reter|N\nFORTMUN_AUX1|simples|N\nFORTMUN_AUX1|regime|0\nFORTMUN_AUX2|numero|6386\nFORTMUN_AUX2|emissao|17/06/2026 19:14:30\nFORTMUN_AUX2|codigo|113680528\nFORTMUN_AUX2|chave|23044001257746455001492000000000638626060113680522\nFORTMUN_AUX2|p_razao|MEDISERVICE OPERADORA DE PLANOS DE SAUDE S.A.\nFORTMUN_AUX2|p_cnpj|57746455001492\nFORTMUN_AUX2|p_im|11005149\nFORTMUN_AUX2|p_municipio|FORTALEZA - CE\nFORTMUN_AUX2|p_endereco|AV WASHINGTON SOARES,3663 - EDSON QUEIROZ CEP:60.81 1-341\nFORTMUN_AUX2|p_complemento|SALA 1001, TORRE 1\nFORTMUN_AUX2|p_email|dependencia@bradescoseguros.co\nFORTMUN_AUX2|t_razao|SINDICATO DOS DELEGADOS DE CARREIRA DO ESTADO\nFORTMUN_AUX2|t_municipio|SALVADOR - BA\nFORTMUN_AUX2|t_endereco|Rua Rua Direita da Piedade, 11, 11 - Barris CEP: 40.070-190\nFORTMUN_AUX2|t_email|administrativo@adpeb.com.br\nFORTMUN_AUX2|discriminacao|Serv de Operacao de Planos Odontologicos 7 2026.\nFORTMUN_AUX2|atividade|4.22|655020001|PLANOS DE SAUDE\nFORTMUN_AUX2|csrf|0,00\nFORTMUN_AUX2|servicos|2.017,20\nFORTMUN_AUX2|ret_federais|0,00\nFORTMUN_AUX2|base|2.017,20\nFORTMUN_AUX2|iss|40,34\nFORTMUN_AUX2|liquido|2.017,20\nFORTMUN_AUX2|iss_retido|0,00\nFORTMUN_AUX2|aliquota|2,00\nFORTMUN_AUX2|iss_reter|N\nFORTMUN_AUX2|simples|N\nFORTMUN_AUX2|regime|0\n'


def _parse(monkeypatch, texto, nome):
    dummy = f"tests/dummy_fortaleza_municipal_{nome}.pdf"
    with open(dummy, "wb") as f:
        f.write(b"%PDF-1.4")
    monkeypatch.setattr("src.extractors.pdf_extractor.extract_text", lambda path: texto)
    try:
        notas = SPPdfExtractor(dummy).parse_multiple()
    finally:
        os.remove(dummy)
    assert len(notas) == 1
    return notas[0]


def _comuns(n):
    p, t, v = n.prestador, n.tomador, n.valores
    assert p.cnpj_cpf == "57746455001492"
    assert p.razao_social == "MEDISERVICE OPERADORA DE PLANOS DE SAUDE S.A."
    assert p.inscricao_municipal == "11005149"
    assert p.endereco.logradouro == "AV WASHINGTON SOARES"
    assert p.endereco.numero == "3663"
    assert p.endereco.bairro == "EDSON QUEIROZ"
    assert p.endereco.complemento == "SALA 1001, TORRE 1"
    assert p.endereco.cep == "60811341"
    assert p.endereco.codigo_municipio == "2304400"
    assert p.endereco.uf == "CE"
    # Impresso cortado na margem ("...bradescoseguros.co"): como impresso, sem completar.
    assert p.email == "dependencia@bradescoseguros.co"

    assert t.cnpj_cpf == "73393696000137"
    assert t.razao_social == "SINDICATO DOS DELEGADOS DE CARREIRA DO ESTADO"
    assert t.endereco.logradouro == "Rua Rua Direita da Piedade"
    assert t.endereco.numero == "11"
    assert t.endereco.bairro == "Barris"
    assert t.endereco.cep == "40070190"
    assert t.endereco.codigo_municipio == "2927408"
    assert t.endereco.uf == "BA"

    assert v.valor_servicos == 2017.20
    assert v.base_calculo == 2017.20
    assert v.aliquota == 0.02
    assert v.valor_iss == 40.34
    assert round(v.base_calculo * v.aliquota, 2) == v.valor_iss
    assert v.iss_retido is False
    assert v.valor_iss_retido == 0.0
    assert (v.valor_pis, v.valor_cofins, v.valor_ir, v.valor_inss, v.valor_csll,
            v.valor_contribuicoes_sociais_retidas) == (0.0,) * 6
    assert v.valor_liquido_nfse == 2017.20

    assert n.servico_codigo == "0422"
    assert n.codigo_cnae == "6550200"
    assert n.optante_simples_nacional is False
    assert n.regime_especial_tributacao is None
    assert n.avisos == []


def test_detecta_fortaleza_municipal_escaneada():
    from src.extractors import fortaleza_nfse_escaneada as fe
    ex = SPPdfExtractor.__new__(SPPdfExtractor)
    for texto in (OCR_TEXT_NF1622, OCR_TEXT_NF6386):
        assert ex._detect_layout_page(texto) == LAYOUT_FORTALEZA
        assert fe.eh_template(texto)
        assert fe.eh_leitura_sem_grade(texto)


def test_nf1622(monkeypatch):
    n = _parse(monkeypatch, OCR_TEXT_NF1622, "1622")
    assert n.numero == "1622"
    assert n.codigo_verificacao == "640570747"
    assert n.data_emissao.strftime("%d/%m/%Y %H:%M:%S") == "19/05/2026 14:30:30"
    assert (n.competencia.year, n.competencia.month) == (2026, 5)
    assert n.discriminacao == "Serv de Operacao de Planos Odontologicos 6 2026."
    assert n.tomador.email == "administrativo@adpeb.com.br"
    _comuns(n)


def test_nf6386(monkeypatch):
    n = _parse(monkeypatch, OCR_TEXT_NF6386, "6386")
    assert n.numero == "6386"
    assert n.codigo_verificacao == "113680528"
    assert n.data_emissao.strftime("%d/%m/%Y %H:%M:%S") == "17/06/2026 19:14:30"
    assert (n.competencia.year, n.competencia.month) == (2026, 6)
    assert n.discriminacao == "Serv de Operacao de Planos Odontologicos 7 2026."
    _comuns(n)


def test_chave_de_acesso_decodificada():
    from src.extractors import fortaleza_nfse_escaneada as fe
    c = fe.decodificar_chave("23044001257746455001492000000000162226050640570746")
    assert (c.cnpj, c.numero, c.aamm, c.codigo8) == ("57746455001492", "1622", "2605", "64057074")
    # Dígito espúrio à esquerda (borda da célula lida como "2") é tolerado.
    c = fe.decodificar_chave("223044001257746455001492000000000638626060113680522")
    assert (c.numero, c.aamm, c.codigo8) == ("6386", "2606", "11368052")
    # CNPJ com dígito trocado não passa no DV -> chave descartada.
    assert fe.decodificar_chave("23044001257749455001492000000000638626060113680522") is None


def test_codigo_sem_leitura_compativel_vira_sentinela():
    """Nenhuma leitura do código bate com a chave -> sentinela + aviso, nunca
    a leitura principal ("413680528") por falta de opção."""
    from src.extractors import fortaleza_nfse_escaneada as fe
    from src.extractors.pdf_extractor import _ibge_resolver
    texto = "\n".join(l for l in OCR_TEXT_NF6386.splitlines() if "|codigo|" not in l)
    nota = fe.extrair(texto, _ibge_resolver, fe.dv_cnpj_ok)
    assert nota.codigo_verificacao == "XXXX-XXXX"
    assert any("Código de Verificação" in a for a in nota.avisos)


def test_pdf_digital_do_mesmo_modelo_nao_muda_de_caminho():
    """A nº 109 (PDF digital, pdfminer) não tem o marcador da releitura."""
    from src.extractors import fortaleza_nfse_escaneada as fe
    from tests.test_fortaleza_ce_data_emissao import MOCK_TEXT
    assert not fe.eh_leitura_sem_grade(MOCK_TEXT)


def test_limpar_grade_apaga_bordas_e_preserva_texto():
    import numpy as np
    from PIL import Image
    from src.extractors import fortaleza_nfse_escaneada as fe
    a = np.full((200, 400), 255, dtype=np.uint8)
    a[50:53, :] = 0            # borda horizontal
    a[:, 300:303] = 0          # borda vertical
    a[100:130, 100:104] = 0    # traço de caractere (30 px < 25 pt * 4)
    a[150:190, 0:200] = 210    # fundo cinza de rótulo
    a[160:180, 50:54] = 20     # caractere sobre o cinza
    out = np.asarray(fe.limpar_grade(Image.fromarray(a), 4.0))
    assert out[51, 10] == 255 and out[10, 301] == 255
    assert out[110, 101] == 0
    assert out[175, 150] == 255 and out[170, 51] == 0
