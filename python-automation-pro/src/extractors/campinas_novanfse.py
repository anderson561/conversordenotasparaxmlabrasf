"""NFS-e de Campinas/SP emitida pelo portal NOVO (novanfse.campinas.sp.gov.br).

Sub-template do `LAYOUT_CAMPINAS` (mesma prefeitura, sistema emissor novo) -
não é uma constante de layout nova: a detecção amplia o ramo Campinas de
`_detect_layout`/`_detect_layout_page` e `parse()` desvia para este módulo
quando `eh_campinas_novanfse` casa.

Achado real 2026-12-01: NFS-e nº 728437 (`NF Superlógica.pdf`, 1 página,
PDF DIGITAL), Superlógica Tecnologias S.A. -> Porto Uno Agencia De Imoveis
Ltda, R$ 783.83. O cabeçalho impresso é "PREFEITURA MUNICIPAL DE CAMPINAS"
(com "DE"), que nenhum padrão do Campinas antigo ("NFSe Campinas",
"Prefeitura Municipal Campinas") casava: a página caía em `LAYOUT_GENERICO`,
era descartada e a conversão terminava com "parece ser baseado em
imagem/scan ou vazio".

Estrutura do texto: TODOS os rótulos da grade ("PRESTADOR DO SERVIÇO",
"CPF/CNPJ:", "Nome:", "Valor Serviços", "Base de Cálculo"...) são desenho,
não texto - a camada de texto só tem os VALORES. O pdfminer ainda embaralha
a grade de tributos (ordem nem por linha nem por coluna), então a leitura é
feita sobre o texto reconstruído LINHA A LINHA pelas coordenadas das
palavras (`texto_por_linhas`, PyMuPDF), em que cada linha da grade sai com
as 5 células na ordem impressa. Valores da grade e o total com PONTO
decimal ("R$ 783.83"); itens da discriminação com VÍRGULA ("R$ 425,96",
desconto entre parênteses "R$ (58,35)").

O rodapé "OUTRAS INFORMAÇÕES" traz rótulo+valor JUNTOS ("CNPJ: ...",
"NFSe: 00728437", "Inscrição municipal:...", "Código de verificação:...") e
serve de conferência do cabeçalho.

Função pura sobre texto (testável sem PDF), exceto `texto_por_linhas`.
Onde a leitura não fecha: sentinela + aviso, nunca valor fabricado.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import datetime
from typing import Callable, List, Optional, Tuple

from ..models.nfse_models import Endereco, Entidade, Valores

_SENTINELA_DOC = '00000000000000'
_SENTINELA_NUMERO = '00000000'
_SENTINELA_CODIGO_VERIFICACAO = '000000000'
_DISCRIMINACAO_PADRAO = 'Serviços prestados conforme nota fiscal.'

_JANELA_CABECALHO = 400
_DOC = r'\d{2}\.\d{3}\.\d{3}/\d{4}-\d{2}|\d{3}\.\d{3}\.\d{3}-\d{2}'
# Valor monetário da grade: ponto decimal ("783.83", "1,234.56", "1234.56").
_NUM_PONTO = r'\d{1,3}(?:,\d{3})+\.\d{2}|\d+\.\d{2}'
# Valor monetário de item: vírgula decimal ("425,96", "1.234,56").
_NUM_VIRGULA = r'\d{1,3}(?:\.\d{3})*,\d{2}'
_TOL = 0.011


@dataclass
class NotaCampinasNova:
    numero: str
    codigo_verificacao: str
    data_emissao: datetime
    competencia: datetime
    prestador: Entidade
    tomador: Entidade
    discriminacao: str
    codigo_servico: str
    valores: Valores
    avisos: List[str] = field(default_factory=list)


# ---------------------------------------------------------------------------
# Detecção
# ---------------------------------------------------------------------------

def eh_campinas_novanfse(texto: str) -> bool:
    """Cabeçalho "PREFEITURA MUNICIPAL DE CAMPINAS" + título "NOTA FISCAL DE
    SERVIÇOS ELETRÔNICA" no topo + endereço do portal novo
    (novanfse.campinas.sp.gov.br). "Campinas" solto (endereço de
    prestador/tomador de outra prefeitura) nunca basta."""
    if not texto:
        return False
    topo = texto[:_JANELA_CABECALHO]
    return bool(
        re.search(r'PREFEITURA\s+MUNICIPAL\s+DE\s+CAMPINAS', topo, re.IGNORECASE)
        and re.search(r'NOTA\s+FISCAL\s+DE\s+SERVI[ÇC]OS\s+ELETR[ÔO]NICA', topo, re.IGNORECASE)
        and re.search(r'novanfse\.campinas\.sp\.gov\.br', texto, re.IGNORECASE))


# ---------------------------------------------------------------------------
# Texto linha a linha (PyMuPDF)
# ---------------------------------------------------------------------------

def texto_por_linhas(pdf_path: str, pagina: int) -> str:
    """Texto da página reconstruído por LINHA VISUAL: palavras agrupadas pelo
    centro vertical (tolerância de 3 pt) e ordenadas da esquerda para a
    direita. `pagina` é 0-based. Página sem palavras -> ''."""
    import pymupdf
    doc = pymupdf.open(pdf_path)
    try:
        palavras = doc[pagina].get_text('words')
    finally:
        doc.close()
    palavras = sorted(palavras, key=lambda w: ((w[1] + w[3]) / 2, w[0]))
    linhas: List[list] = []
    for w in palavras:
        yc = (w[1] + w[3]) / 2
        if linhas and abs(yc - linhas[-1][0]) <= 3:
            linhas[-1][1].append(w)
        else:
            linhas.append([yc, [w]])
    return '\n'.join(' '.join(p[4] for p in sorted(ws, key=lambda w: w[0])) for _, ws in linhas)


# ---------------------------------------------------------------------------
# Utilitários
# ---------------------------------------------------------------------------

def _colapsa(s: Optional[str]) -> str:
    return re.sub(r'\s+', ' ', s or '').strip()


def _br(x: float) -> str:
    return f"{x:,.2f}".replace(',', '#').replace('.', ',').replace('#', '.')


def _valor(tok: str) -> Optional[float]:
    """Número da grade/itens: aceita ponto decimal ("783.83", "1,234.56") ou
    vírgula decimal ("425,96", "1.234,56"); qualquer outra forma -> None."""
    tok = tok.strip()
    if re.fullmatch(_NUM_PONTO, tok):
        return float(tok.replace(',', ''))
    if re.fullmatch(_NUM_VIRGULA, tok):
        return float(tok.replace('.', '').replace(',', '.'))
    return None


def _percentual(tok: str) -> Optional[float]:
    """Alíquota impressa "2.0000" (ou "2,00") -> 2.0; outra forma -> None."""
    tok = tok.strip()
    if re.fullmatch(r'\d{1,3}(?:[.,]\d{1,4})?', tok):
        return float(tok.replace(',', '.'))
    return None


def _data(d: str) -> Optional[datetime]:
    try:
        dia, mes, ano = (int(x) for x in d.split('/'))
        return datetime(ano, mes, dia)
    except ValueError:
        return None


# ---------------------------------------------------------------------------
# Entidades
# ---------------------------------------------------------------------------

def _separar_endereco(raw: str) -> Tuple[str, str, Optional[str], Optional[str]]:
    """"<logradouro>, <número>[, <complemento>][ - <bairro>]" ->
    (logradouro, número, complemento, bairro). Número com separador de
    milhar ("1.057") sai só com dígitos ("1057")."""
    s = _colapsa(raw)
    bairro = None
    m = re.search(r'\s+-\s+(.+)$', s)
    if m:
        bairro = m.group(1).strip()
        s = s[:m.start()]
    partes = [p.strip() for p in s.split(',') if p.strip()]
    if not partes:
        return 'Não informado', 'S/N', None, bairro
    logradouro = partes.pop(0)
    numero = 'S/N'
    if partes and re.fullmatch(r'\d{1,3}(?:\.\d{3})+|\d+[A-Za-z]?|S\s*/?\s*N', partes[0], re.IGNORECASE):
        numero = re.sub(r'[\s.]', '', partes.pop(0)).upper()
    complemento = ', '.join(partes) or None
    return logradouro, numero, complemento, bairro


def _entidade(papel: str, linhas: List[str], resolver, validar_doc: Callable[[str], bool],
              avisos: List[str]) -> Entidade:
    """Bloco de 5 linhas a partir da linha do CPF/CNPJ:
    [doc (+IM)], [nome (+"Inscrição Estadual:")], [endereço],
    [CEP (+bairro, só no tomador)], [município UF]."""
    eh_prestador = papel == 'prestador'
    linhas = (linhas + [''] * 5)[:5]
    l_doc, l_nome, l_end, l_cep, l_mun = linhas

    doc = _SENTINELA_DOC
    m = re.match(r'\s*(' + _DOC + r')\b', l_doc)
    if m:
        doc = re.sub(r'\D', '', m.group(1))
        if not validar_doc(doc):
            avisos.append(f"CNPJ/CPF do {papel} ({doc}) não passa na validação do dígito "
                          "verificador - mantido como impresso; conferir na nota")
    else:
        avisos.append(f"CNPJ/CPF do {papel} não lido - mantido como sentinela {_SENTINELA_DOC}; "
                      "conferir na nota")
    resto_doc = l_doc[m.end():] if m else l_doc
    im = None
    m_im = re.search(r'(?:Inscri[çc][ãa]o\s+Municipal\s*:)?\s*([0-9][0-9.\-/]*)\s*$', resto_doc, re.IGNORECASE)
    if m_im:
        im = re.sub(r'\D', '', m_im.group(1)) or None

    razao = _colapsa(re.split(r'\s+Inscri[çc][ãa]o\s+Estadual\s*:', l_nome, maxsplit=1,
                              flags=re.IGNORECASE)[0])
    if not razao:
        razao = 'Prestador Não Identificado' if eh_prestador else 'Tomador Não Identificado'
        avisos.append(f"Razão social do {papel} não encontrada - conferir na nota")

    logradouro, numero, complemento, bairro = _separar_endereco(l_end)

    cep = '00000000'
    m = re.match(r'\s*(\d{5})-?(\d{3})\b(.*)$', l_cep)
    if m:
        cep = m.group(1) + m.group(2)
        if _colapsa(m.group(3)):
            bairro = _colapsa(m.group(3))
    else:
        avisos.append(f"CEP do {papel} não lido - mantido 00000000; conferir na nota")

    municipio, uf = '', ''
    m = re.match(r'\s*(.+?)\s+([A-Z]{2})\s*$', l_mun)
    if m:
        municipio, uf = _colapsa(m.group(1)), m.group(2)
    if eh_prestador and not municipio:
        municipio, uf = 'Campinas', 'SP'
        avisos.append("Município do prestador não lido - assumido Campinas/SP (prefeitura emissora); "
                      "conferir na nota")
    codigo = ''
    if municipio and uf:
        codigo = resolver.extract_and_validate(municipio, uf, city_hint=municipio)
    else:
        avisos.append(f"Município/UF do {papel} não lidos - conferir o código IBGE na nota")
        codigo = resolver.extract_and_validate(municipio or 'Não informado', uf or resolver.default_uf)

    return Entidade(
        cnpj_cpf=doc,
        inscricao_municipal=im,
        razao_social=razao,
        endereco=Endereco(
            logradouro=logradouro,
            numero=numero,
            complemento=complemento,
            bairro=bairro or 'Não informado',
            codigo_municipio=codigo,
            municipio=municipio or None,
            uf=uf or resolver.default_uf,
            cep=cep,
        ),
    )


# ---------------------------------------------------------------------------
# Serviços e valores
# ---------------------------------------------------------------------------

_RE_ITEM = re.compile(r'^(.+?)\s+R\$\s*(\()?\s*(' + _NUM_VIRGULA + r'|' + _NUM_PONTO + r')\s*(\))?\s*$')
_RE_CELULA = re.compile(r'R\$\s*(\S+)|(\S+)\s*%')


def _itens(linhas: List[str]) -> List[Tuple[str, str, float]]:
    """Linhas "<descrição> R$ <valor>" -> [(descrição, valor impresso, valor)].
    Valor entre parênteses é desconto (negativo)."""
    itens = []
    for linha in linhas:
        m = _RE_ITEM.match(linha.strip())
        if not m:
            continue
        v = _valor(m.group(3))
        if v is None:
            continue
        negativo = bool(m.group(2) and m.group(4))
        impresso = f"R$ ({m.group(3)})" if negativo else f"R$ {m.group(3)}"
        itens.append((_colapsa(m.group(1)), impresso, -v if negativo else v))
    return itens


def _linha_grade(linha: str) -> Optional[List[Tuple[Optional[float], bool]]]:
    """Linha de valores da grade (só células "R$ x" / "x %", sem nada mais)
    -> [(valor, é_percentual)]; qualquer outra linha -> None. Linhas de
    percentual entre parênteses ("(0.00 %)") não são linha de valores."""
    s = linha.strip()
    if not s or s.startswith('('):
        return None
    if _RE_CELULA.sub('', s).strip():
        return None
    return [(_valor(a) if a else _percentual(b), not a) for a, b in _RE_CELULA.findall(s)]


def _grade(linhas: List[str], avisos: List[str]):
    """3 linhas de 5 células, na ordem impressa:
    1) Valor Serviços | Base de Cálculo | Alíquota ISS (%) | Valor ISS retido | Valor do ISS
    2) Desconto Incondicional | Desconto Condicional | PIS | COFINS | INSS
    3) IRRF | CSLL | Outras Retenções | Valor deduções | Valor Líquido
    Qualquer linha fora do formato -> None (nada é deslocado de coluna)."""
    grade = [g for g in (_linha_grade(l) for l in linhas) if g is not None]
    # Só a 3ª célula da 1ª linha (Alíquota) é percentual; toda célula legível.
    formato_ok = len(grade) == 3 and all(
        len(g) == 5 and all(v is not None and pct == (i == 0 and j == 2) for j, (v, pct) in enumerate(g))
        for i, g in enumerate(grade))
    if not formato_ok:
        avisos.append("Grade de tributos (Valor Serviços/Base/Alíquota/ISS/retenções/Líquido) fora do "
                      f"formato esperado ({len(grade)} linha(s) de valores lidas, esperadas 3 de 5 "
                      "células) - tributos mantidos 0,00; conferir na nota")
        return None
    return [[v for v, _ in g] for g in grade]


def _valores(texto: str, linhas: List[str], itens: List[Tuple[str, str, float]],
             avisos: List[str]) -> Valores:
    total = None
    m = re.search(r'VALOR\s+TOTAL\s+DO\s+SERVI[ÇC]O\s+R\$\s*(\S+)', texto, re.IGNORECASE)
    if m:
        total = _valor(m.group(1))

    grade = _grade(linhas, avisos)
    if grade is None:
        serv = total if total is not None else 0.0
        if total is None:
            avisos.append("Valor dos serviços não lido - mantido 0,00; preencher conforme a nota")
        return Valores(valor_servicos=serv, base_calculo=serv, aliquota=0.0,
                       valor_liquido_nfse=serv)

    (serv, base, aliq_pct, iss_ret, iss), (desc_inc, desc_cond, pis, cofins, inss), \
        (ir, csll, outras, deducoes, liquido) = grade

    if total is not None and abs(total - serv) > _TOL:
        avisos.append(f"\"VALOR TOTAL DO SERVIÇO\" (R$ {_br(total)}) diverge do \"Valor Serviços\" da "
                      f"grade (R$ {_br(serv)}) - mantido o da grade; conferir na nota")
    if itens:
        soma = round(sum(v for _, _, v in itens), 2)
        if abs(soma - serv) > _TOL:
            avisos.append(f"Soma dos itens da discriminação (R$ {_br(soma)}) diverge do Valor dos "
                          f"Serviços (R$ {_br(serv)}) - mantido o impresso; conferir na nota")

    aliquota = aliq_pct / 100
    if aliquota > 0.05 + 1e-9:
        avisos.append(f"Alíquota lida {_br(aliq_pct)}% acima do teto legal de 5% "
                      "(LC 116/2003 art. 8º) - erro de leitura, mantida 0,00; conferir na nota")
        aliquota = 0.0
    if iss and aliquota and abs(round(base * aliquota, 2) - iss) > _TOL:
        avisos.append(f"Valor do ISS impresso (R$ {_br(iss)}) não fecha com Base x Alíquota "
                      f"(R$ {_br(base)} x {_br(aliquota * 100)}%) - mantido o impresso; conferir na nota")
    calc = round(serv - (pis + cofins + inss + ir + csll + outras + iss_ret + desc_inc + desc_cond), 2)
    if abs(calc - liquido) > _TOL:
        avisos.append(f"Valor Líquido impresso (R$ {_br(liquido)}) não fecha com Serviços - retenções - "
                      f"descontos (R$ {_br(calc)}) - mantido o impresso; conferir na nota")

    return Valores(
        valor_servicos=serv,
        valor_deducoes=deducoes,
        valor_pis=pis,
        valor_cofins=cofins,
        valor_inss=inss,
        valor_ir=ir,
        valor_csll=csll,
        outras_retencoes=outras,
        base_calculo=base,
        aliquota=aliquota,
        valor_iss=iss,
        iss_retido=iss_ret > 0,
        valor_iss_retido=iss_ret,
        valor_liquido_nfse=liquido,
        desconto_incondicionado=desc_inc,
        desconto_condicionado=desc_cond,
    )


def _item_lc116(texto: str, avisos: List[str]) -> Tuple[str, Optional[re.Match]]:
    """"010501002 - Desenvolvimento..." -> "0105" (item 1.05 da LC 116): os 4
    primeiros dígitos do código municipal de 9 dígitos são o item; o resto é
    o desdobramento municipal."""
    m = re.search(r'^\s*(\d{2})(\d{2})(\d{5})\s*-\s*\S', texto, re.MULTILINE)
    if m:
        if 1 <= int(m.group(1)) <= 40:
            return m.group(1) + m.group(2), m
        avisos.append(f"Código do serviço impresso ({m.group(1)}{m.group(2)}{m.group(3)}) não começa por "
                      "um item da LC 116/2003 - mantido como \"0000\"; classificar o serviço manualmente")
        return '0000', m
    avisos.append("Código do serviço não encontrado - mantido como \"0000\"; "
                  "classificar o serviço manualmente")
    return '0000', None


# ---------------------------------------------------------------------------
# Entrada
# ---------------------------------------------------------------------------

def extrair(texto: str, resolver, validar_doc: Callable[[str], bool]) -> NotaCampinasNova:
    """`texto` = saída de `texto_por_linhas` (uma linha visual por linha)."""
    avisos: List[str] = []
    linhas = [l.rstrip() for l in texto.splitlines()]

    # Número: cabeçalho ("Número da NFS-e" ... número) x rodapé ("NFSe: 00728437").
    m_cab = re.search(r'N[úu]mero\s+da\s+NFS-?e\s*\n[^\n]*?(\d{1,15})\s*$', texto, re.IGNORECASE | re.MULTILINE)
    m_rod = re.search(r'^\s*NFS-?e\s*:\s*(\d{1,15})\s*$', texto, re.IGNORECASE | re.MULTILINE)
    n_cab = m_cab.group(1).lstrip('0') if m_cab else None
    n_rod = m_rod.group(1).lstrip('0') if m_rod else None
    if n_cab and n_rod and n_cab != n_rod:
        avisos.append(f"Número da NFS-e do cabeçalho ({n_cab}) diverge do rodapé ({n_rod}) - mantido o "
                      "do cabeçalho; conferir na nota")
    numero = n_cab or n_rod
    if not numero:
        numero = _SENTINELA_NUMERO
        avisos.append(f"Número da nota não lido - mantido como sentinela {_SENTINELA_NUMERO}; conferir na nota")

    m_cab = re.search(r'C[óo]digo\s+de\s+Verifica[çc][ãa]o\s*\n(?:[^\n]*NOTA\s+FISCAL[^\n]*\n)?\s*([A-Za-z0-9]{4,20})\s*$',
                      texto, re.IGNORECASE | re.MULTILINE)
    m_rod = re.search(r'C[óo]digo\s+de\s+verifica[çc][ãa]o\s*:\s*([A-Za-z0-9]{4,20})\s*$',
                      texto, re.IGNORECASE | re.MULTILINE)
    cv_cab = m_cab.group(1) if m_cab else None
    cv_rod = m_rod.group(1) if m_rod else None
    if cv_cab and cv_rod and cv_cab != cv_rod:
        avisos.append(f"Código de Verificação do cabeçalho ({cv_cab}) diverge do rodapé ({cv_rod}) - "
                      "mantido o do rodapé; conferir na nota")
    codigo_verificacao = cv_rod or cv_cab
    if not codigo_verificacao:
        codigo_verificacao = _SENTINELA_CODIGO_VERIFICACAO
        avisos.append("Código de Verificação não lido - conferir na nota")

    m = re.search(r'Data\s+de\s+Emiss[ãa]o\s*\n\s*(\d{2}/\d{2}/\d{4})', texto, re.IGNORECASE)
    emissao = _data(m.group(1)) if m else None
    if emissao is None:
        emissao = datetime.now()
        avisos.append("Data de emissão não lida - usada a data atual; conferir na nota")
    competencia = datetime(emissao.year, emissao.month, 1)

    # Entidades: as 2 primeiras linhas que começam por CPF/CNPJ, 5 linhas cada.
    idx_docs = [i for i, l in enumerate(linhas) if re.match(r'\s*(?:' + _DOC + r')\b', l)]
    blocos = [linhas[i:i + 5] for i in idx_docs[:2]]
    while len(blocos) < 2:
        blocos.append([])
    prestador = _entidade('prestador', blocos[0], resolver, validar_doc, avisos)
    tomador = _entidade('tomador', blocos[1], resolver, validar_doc, avisos)
    m_rod = re.search(r'^\s*CNPJ\s*:\s*(\d{14})\s*$', texto, re.IGNORECASE | re.MULTILINE)
    if m_rod and prestador.cnpj_cpf != _SENTINELA_DOC and m_rod.group(1) != prestador.cnpj_cpf:
        avisos.append(f"CNPJ do prestador ({prestador.cnpj_cpf}) diverge do rodapé ({m_rod.group(1)}) - "
                      "conferir na nota")
    m_rod = re.search(r'Inscri[çc][ãa]o\s+municipal\s*:\s*(\d+)\s*$', texto, re.IGNORECASE | re.MULTILINE)
    if m_rod:
        if prestador.inscricao_municipal is None:
            prestador.inscricao_municipal = m_rod.group(1)
        elif prestador.inscricao_municipal != m_rod.group(1):
            avisos.append(f"Inscrição Municipal do prestador ({prestador.inscricao_municipal}) diverge do "
                          f"rodapé ({m_rod.group(1)}) - conferir na nota")

    # Discriminação: linhas "<descrição> R$ <valor>" entre o fim do tomador e o total.
    m_total = next((i for i, l in enumerate(linhas)
                    if re.search(r'VALOR\s+TOTAL\s+DO\s+SERVI[ÇC]O', l, re.IGNORECASE)), len(linhas))
    ini_itens = idx_docs[1] + 5 if len(idx_docs) > 1 else m_total
    itens = _itens(linhas[ini_itens:m_total])
    if itens:
        discriminacao = ' | '.join(f"{d} {v}" for d, v, _ in itens)
    else:
        discriminacao = _DISCRIMINACAO_PADRAO
        avisos.append("Descrição dos itens não lida - discriminação genérica; conferir na nota")

    codigo_servico, _ = _item_lc116('\n'.join(linhas[m_total:]), avisos)
    valores = _valores(texto, linhas[m_total + 1:], itens, avisos)

    return NotaCampinasNova(
        numero=numero,
        codigo_verificacao=codigo_verificacao,
        data_emissao=emissao,
        competencia=competencia,
        prestador=prestador,
        tomador=tomador,
        discriminacao=discriminacao,
        codigo_servico=codigo_servico,
        valores=valores,
        avisos=avisos,
    )
