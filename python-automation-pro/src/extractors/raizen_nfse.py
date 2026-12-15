"""NFS-e de São Paulo/SP REPRODUZIDA pela Raízen (`LAYOUT_RAIZEN`).

Achado real 2026-12-15: `RAIZEN 11-2026.pdf` - nota nº 4431, RAIZEN
COMERCIALIZADORA DE ENERGIA LTDA (CNPJ 52.004.535/0001-34, São Paulo/SP) ->
GUARAJUBA MALLS S/A (CNPJ 24.890.395/0001-03, Camaçari/BA), R$ 2.000,93,
ISS 5% não retido, PIS/COFINS/CSLL/IRRF retidos em separado, líquido
R$ 1.877,87. PDF DIGITAL de 1 página. Não é o espelho da Prefeitura de São
Paulo: é um documento da própria Raízen ("Essa é uma nota gerada pela RAÍZEN a
partir dos dados disponibilizados no site da prefeitura"), com logo "raízen
power", cartões "Número da Nota / Referência / Vencimento / Valor Líquido a
pagar", blocos TOMADOR | PRESTADOR lado a lado, "SERVIÇO PRESTADO", "RESUMO
FINANCEIRO" | "OUTRAS INFORMAÇÕES", "DADOS BANCÁRIOS" e "CONSULTA DA NOTA".
Sem layout próprio a página caía em `LAYOUT_GENERICO` (nenhuma marca da
cadeia de detecção casa: não há "PREFEITURA DO MUNICÍPIO DE SÃO PAULO"), era
descartada como "Layout não reconhecido" e a conversão terminava com a
mensagem enganosa "parece ser baseado em imagem/scan ou vazio".

O `extract_text()` do pdfminer devolve as colunas intercaladas (todos os
rótulos de um bloco antes de todos os valores; tomador e prestador
misturados). Por isso os campos são lidos de SEGMENTOS posicionados - trechos
contíguos de texto de uma mesma linha visual, com a coordenada x - lidos dos
`LTChar` da página (`ler_segmentos`) e separados em coluna esquerda/direita
pelo meio da página. `extrair` é pura sobre os segmentos (testável sem PDF).

Regras fiscais: nada é fabricado. O que a nota não imprime fica vazio /
sentinela com aviso; as conferências (ISS = base × alíquota; líquido =
serviço − retenções) que não fecham viram aviso.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import datetime
from typing import Callable, List, Optional, Sequence, Tuple

from ..models.nfse_models import Endereco, Entidade, Valores

# (y da linha, x0 do trecho, texto do trecho) - y cresce para CIMA (pdfminer).
Segmento = Tuple[float, float, str]

_SENTINELA_DOC = '00000000000000'
_SENTINELA_NUMERO = '00000000'
_SENTINELA_CV = '000000000'
_NAO_INFORMADO = 'Não informado'
_DISCRIMINACAO_PADRAO = 'Serviços prestados conforme nota fiscal.'

# Tolerância vertical para dois caracteres estarem na mesma linha visual
# (mesma de `SPPdfExtractor._reconstruir_texto_por_coordenadas`).
_TOL_LINHA = 2.5
# Espaço horizontal (pt) acima do qual dois caracteres da mesma linha ficam
# em trechos diferentes (rótulo | valor, coluna | coluna). Os espaços entre
# palavras são caracteres próprios no PDF, então o vão dentro de um trecho é
# ~0.
_VAO_SEGMENTO = 6.0
# Largura da página A4 em pt; o meio separa TOMADOR (esq.) de PRESTADOR (dir.)
# e RESUMO FINANCEIRO (esq.) de OUTRAS INFORMAÇÕES (dir.).
LARGURA_PADRAO = 595.32

_MOEDA = r'\d{1,3}(?:\.?\d{3})*,\d{2}'
_DOC = r'\d{2}\.?\d{3}\.?\d{3}\s*/\s*\d{4}\s*-?\s*\d{2}|\d{3}\.?\d{3}\.?\d{3}\s*-?\s*\d{2}'

_MESES = {
    'janeiro': 1, 'fevereiro': 2, 'marco': 3, 'março': 3, 'abril': 4, 'maio': 5,
    'junho': 6, 'julho': 7, 'agosto': 8, 'setembro': 9, 'outubro': 10,
    'novembro': 11, 'dezembro': 12,
}


@dataclass
class NotaRaizen:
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

_RE_MARCA_RAIZEN = re.compile(
    r'nota\s+gerada\s+pela\s+RA[ÍI]ZEN\s+a\s+partir\s+dos\s+dados\s+disponibilizados'
    r'\s+no\s+site\s+da\s+prefeitura', re.IGNORECASE)
_RE_TITULO = re.compile(
    r'NOTA\s+FISCAL\s+ELETR[ÔÓO]NICA\s+DE\s+SERVI[ÇC]OS\s*-\s*NFS-?e', re.IGNORECASE)


def eh_raizen(texto: str) -> bool:
    """Frase de reprodução da Raízen + título da NFS-e. Nenhuma das duas
    basta sozinha (o título é comum a vários municípios)."""
    return bool(texto and _RE_MARCA_RAIZEN.search(texto) and _RE_TITULO.search(texto))


# ---------------------------------------------------------------------------
# Leitura posicional
# ---------------------------------------------------------------------------

def ler_segmentos(pdf_path: str, pagina: int) -> Tuple[List[Segmento], float]:
    """Segmentos da página `pagina` (0-based) e a largura da página, a partir
    dos `LTChar` do pdfminer. Lista vazia se a página não tem camada de
    texto."""
    from pdfminer.high_level import extract_pages
    from pdfminer.layout import LTChar

    chars = []
    largura = LARGURA_PADRAO

    def _walk(obj):
        if isinstance(obj, LTChar):
            chars.append((obj.y0, obj.x0, obj.x1, obj.get_text()))
        elif hasattr(obj, '__iter__'):
            for filho in obj:
                _walk(filho)

    for page in extract_pages(pdf_path, page_numbers=[pagina]):
        largura = float(page.width)
        _walk(page)
    return agrupar_segmentos(chars), largura


def agrupar_segmentos(chars: Sequence[Tuple[float, float, float, str]]) -> List[Segmento]:
    """Caracteres (y0, x0, x1, texto) -> segmentos (y, x0, texto), de cima
    para baixo e da esquerda para a direita."""
    linhas: List[Tuple[float, List[Tuple[float, float, str]]]] = []
    for y0, x0, x1, ch in sorted(chars, key=lambda c: -c[0]):
        if linhas and abs(linhas[-1][0] - y0) <= _TOL_LINHA:
            linhas[-1][1].append((x0, x1, ch))
        else:
            linhas.append((y0, [(x0, x1, ch)]))
    segmentos: List[Segmento] = []
    for y, cs in linhas:
        cs.sort(key=lambda c: c[0])
        atual, x_ini, x_fim = '', None, None
        for x0, x1, ch in cs:
            if x_fim is not None and x0 - x_fim > _VAO_SEGMENTO:
                if atual.strip():
                    segmentos.append((round(y, 1), round(x_ini, 1), _colapsa(atual)))
                atual, x_ini = '', None
            if x_ini is None:
                if not ch.strip():
                    continue
                x_ini = x0
            atual += ch
            x_fim = x1 if ch.strip() else x_fim
        if atual.strip():
            segmentos.append((round(y, 1), round(x_ini, 1), _colapsa(atual)))
    return segmentos


def _linhas(segmentos: Sequence[Segmento], filtro=lambda x0: True) -> List[str]:
    """Junta os segmentos (que passam no filtro de x) por linha visual,
    separados por " | "."""
    por_y: List[Tuple[float, List[Tuple[float, str]]]] = []
    for y, x0, txt in segmentos:
        if not filtro(x0):
            continue
        if por_y and abs(por_y[-1][0] - y) <= _TOL_LINHA:
            por_y[-1][1].append((x0, txt))
        else:
            por_y.append((y, [(x0, txt)]))
    return [' | '.join(t for _, t in sorted(itens)) for _, itens in por_y]


# ---------------------------------------------------------------------------
# Utilitários
# ---------------------------------------------------------------------------

def _colapsa(s: Optional[str]) -> str:
    return re.sub(r'\s+', ' ', s or '').strip()


def _valor_br(s: str) -> float:
    return float(s.replace('.', '').replace(',', '.'))


def _br(x: float) -> str:
    return f"{x:,.2f}".replace(',', '#').replace('.', ',').replace('#', '.')


def _vazio(s: Optional[str]) -> bool:
    """Campo impresso como "----" (ou em branco)."""
    return not re.search(r'[0-9A-Za-zÀ-ú]', s or '')


def _sem_rotulo(linha: str) -> str:
    return _colapsa(linha.replace('|', ' '))


def _bloco(linhas: List[str], inicio: str, fim: str) -> List[str]:
    """Linhas de `inicio` (exclusive) até a 1ª linha que casa `fim`
    (inclusive)."""
    out, dentro = [], False
    for ln in linhas:
        if not dentro:
            if re.search(inicio, ln, re.IGNORECASE):
                dentro = True
            continue
        out.append(ln)
        if re.search(fim, ln, re.IGNORECASE):
            break
    return out


def _valor_rotulo(linhas: List[str], rotulo: str) -> Optional[str]:
    """Valor na mesma linha do rótulo ("Rótulo: | valor"); None se ausente."""
    for ln in linhas:
        m = re.match(r'\s*' + rotulo + r'\s*:?\s*\|?\s*(.*)$', ln, re.IGNORECASE)
        if m:
            return _sem_rotulo(m.group(1))
    return None


# ---------------------------------------------------------------------------
# Entidades
# ---------------------------------------------------------------------------

def separar_endereco(texto: str) -> Tuple[str, str, Optional[str], str, str]:
    """"<logradouro> - <número>[ <complemento>] - <bairro> - CEP: <cep>" ->
    (logradouro, número, complemento, bairro, cep). Parte não impressa fica
    vazia (o chamador decide o sentinela)."""
    t = _colapsa(texto)
    cep = ''
    m = re.search(r'CEP\s*:?\s*(\d{2}\.?\d{3})\s*-?\s*(\d{3})', t, re.IGNORECASE)
    if m:
        cep = re.sub(r'\D', '', m.group(1) + m.group(2))
        t = t[:m.start()]
    partes = [p.strip() for p in re.split(r'(?:^|\s)-(?=\s|$)', t)]
    while partes and not partes[-1]:
        partes.pop()
    logradouro = partes[0] if partes else ''
    numero_compl = partes[1] if len(partes) > 1 else ''
    bairro = ' - '.join(p for p in partes[2:] if p)
    numero, complemento = '', None
    if numero_compl:
        n, _, resto = numero_compl.partition(' ')
        numero, complemento = n, (resto.strip() or None)
    return logradouro, numero, complemento, bairro, cep


def _entidade(papel: str, linhas: List[str], resolver, validar_doc: Callable[[str], bool],
              avisos: List[str]) -> Entidade:
    eh_prestador = papel == 'prestador'
    razao = _sem_rotulo(linhas[0]) if linhas and not re.match(r'\s*CNPJ|\s*CPF', linhas[0], re.I) else ''
    if not razao:
        razao = 'Prestador Não Identificado' if eh_prestador else 'Tomador Não Identificado'
        avisos.append(f"Razão social do {papel} não encontrada - conferir na nota")

    doc = _SENTINELA_DOC
    m = re.search(r'(?:CNPJ|CPF)\s*:?[\s|]*(' + _DOC + r')', '\n'.join(linhas), re.IGNORECASE)
    if m:
        doc = re.sub(r'\D', '', m.group(1))
        if not validar_doc(doc):
            avisos.append(f"CNPJ/CPF do {papel} ({doc}) não passa na validação do dígito "
                          "verificador - mantido como impresso; conferir na nota")
    else:
        avisos.append(f"CNPJ/CPF do {papel} não lido - mantido como sentinela {_SENTINELA_DOC}; "
                      "conferir na nota")

    im_raw = _valor_rotulo(linhas, r'Inscri[çc][ãa]o\s+Municipal')
    im = None if _vazio(im_raw) else (re.sub(r'\D', '', im_raw) or None)

    # Endereço: linhas entre "Inscrição Municipal" e "Município" (o rótulo
    # "Endereço:" fica centralizado ENTRE as duas linhas do valor).
    i_ini = next((i for i, ln in enumerate(linhas) if re.match(r'\s*Inscri[çc][ãa]o', ln, re.I)), None)
    i_fim = next((i for i, ln in enumerate(linhas) if re.match(r'\s*Munic[íi]pio', ln, re.I)), None)
    end_txt = ''
    if i_ini is not None and i_fim is not None and i_fim > i_ini:
        end_txt = ' '.join(re.sub(r'Endere[çc]o\s*:', ' ', ln, flags=re.I).replace('|', ' ')
                           for ln in linhas[i_ini + 1:i_fim])
    logradouro, numero, complemento, bairro, cep = separar_endereco(end_txt)
    if not logradouro:
        logradouro = _NAO_INFORMADO
        avisos.append(f"Logradouro do {papel} não impresso na nota - preenchido "
                      f"\"{_NAO_INFORMADO}\"; conferir no cadastro antes de importar")
    if not numero:
        numero = 'S/N'
    if not bairro:
        bairro = _NAO_INFORMADO
    if len(cep) != 8:
        cep = '00000000'
        avisos.append(f"CEP do {papel} não lido - mantido 00000000; conferir na nota")

    municipio, uf = '', ''
    mun_raw = _valor_rotulo(linhas, r'Munic[íi]pio') or ''
    m = re.match(r'(.+?)\s*-\s*([A-Za-z]{2})$', mun_raw)
    if m:
        municipio, uf = _colapsa(m.group(1)), m.group(2).upper()
    if municipio and uf:
        codigo = resolver.extract_and_validate(municipio, uf, city_hint=municipio)
    else:
        avisos.append(f"Município/UF do {papel} não lidos - conferir o código IBGE na nota")
        codigo = resolver.extract_and_validate(municipio or _NAO_INFORMADO, uf or resolver.default_uf)

    email = _valor_rotulo(linhas, r'E-?\s?mail')
    return Entidade(
        cnpj_cpf=doc,
        inscricao_municipal=im,
        razao_social=razao,
        email=None if _vazio(email) else email,
        endereco=Endereco(
            logradouro=logradouro,
            numero=numero,
            complemento=complemento,
            bairro=bairro,
            codigo_municipio=codigo,
            municipio=municipio or None,
            uf=uf or resolver.default_uf,
            cep=cep,
        ),
    )


# ---------------------------------------------------------------------------
# Cabeçalho, serviço e valores
# ---------------------------------------------------------------------------

def _cabecalho(linhas: List[str], texto: str, avisos: List[str]):
    """Cartões "Número da Nota | Referência: | Vencimento: | Valor Líquido a
    pagar:" com os valores na linha de baixo, pareados pela posição."""
    numero, referencia, liquido_cartao = None, None, None
    for i, ln in enumerate(linhas[:-1]):
        rot = [r.strip() for r in ln.split('|')]
        if not any(re.match(r'N[úu]mero\s+da\s+Nota', r, re.I) for r in rot):
            continue
        val = [v.strip() for v in linhas[i + 1].split('|')]
        if len(val) != len(rot):
            avisos.append("Cartões do cabeçalho (Número/Referência/Vencimento/Líquido) com "
                          "quantidade de valores diferente da de rótulos - conferir na nota")
            break
        for r, v in zip(rot, val):
            if re.match(r'N[úu]mero\s+da\s+Nota', r, re.I) and re.fullmatch(r'\d{1,15}', v):
                numero = v.lstrip('0') or '0'
            elif re.match(r'Refer[êe]ncia', r, re.I):
                referencia = v
            elif re.match(r'Valor\s+L[íi]quido', r, re.I):
                m = re.search(_MOEDA, v)
                liquido_cartao = _valor_br(m.group(0)) if m else None
        break
    if numero is None:
        numero = _SENTINELA_NUMERO
        avisos.append(f"Número da nota não lido - mantido {_SENTINELA_NUMERO}; conferir na nota")

    cvs = re.findall(r'C[óo]digo\s+de\s+Verifica[çc][ãa]o\s*:\s*([A-Z0-9]{4,})', texto, re.IGNORECASE)
    if not cvs:
        cv = _SENTINELA_CV
        avisos.append(f"Código de verificação não lido - mantido {_SENTINELA_CV}; conferir na nota")
    else:
        cv = cvs[0].upper()
        if any(c.upper() != cv for c in cvs[1:]):
            avisos.append(f"Código de verificação impresso de formas diferentes ({', '.join(cvs)}) "
                          f"- usado {cv}; conferir na nota")

    emissao = None
    m = re.search(r'Emiss[ãa]o\s*:\s*(\d{2})/(\d{2})/(\d{4})', texto, re.IGNORECASE)
    if m:
        try:
            emissao = datetime(int(m.group(3)), int(m.group(2)), int(m.group(1)))
        except ValueError:
            emissao = None
    if emissao is None:
        emissao = datetime(1900, 1, 1)
        avisos.append("Data de emissão não lida - conferir na nota")

    competencia = None
    if referencia:
        m = re.fullmatch(r'([A-Za-zçÇ]+)\s*/\s*(\d{4})', referencia)
        if m and m.group(1).lower() in _MESES:
            competencia = datetime(int(m.group(2)), _MESES[m.group(1).lower()], 1)
        m = m or re.fullmatch(r'(\d{1,2})\s*/\s*(\d{4})', referencia)
        if competencia is None and m and m.group(1).isdigit() and 1 <= int(m.group(1)) <= 12:
            competencia = datetime(int(m.group(2)), int(m.group(1)), 1)
    if competencia is None:
        competencia = datetime(emissao.year, emissao.month, 1)
        avisos.append("Referência (competência) não lida - usado o mês da emissão; conferir na nota")
    return numero, cv, emissao, competencia, liquido_cartao


def _servico(linhas: List[str], avisos: List[str]) -> Tuple[str, str]:
    codigo = ''
    for ln in linhas:
        m = re.match(r'\s*C[óo]digo\s+do\s+Servi[çc]o\s*:?[\s|]*(\d{4,5})\s*-', ln, re.IGNORECASE)
        if m:
            codigo = m.group(1)
            break
    if not codigo:
        codigo = '0000'
        avisos.append("Código do serviço não lido - mantido 0000; conferir na nota")
    partes, dentro = [], False
    for ln in linhas:
        if not dentro:
            m = re.match(r'\s*Descri[çc][ãa]o\s*:\s*\|?\s*(.*)$', ln, re.IGNORECASE)
            if m:
                dentro = True
                partes.append(m.group(1))
            continue
        if re.search(r'RESUMO\s+FINANCEIRO|OUTRAS\s+INFORMA', ln, re.IGNORECASE):
            break
        partes.append(ln)
    disc = _sem_rotulo(' '.join(partes))
    if not disc:
        disc = _DISCRIMINACAO_PADRAO
        avisos.append("Descrição do serviço não lida - usado texto padrão; conferir na nota")
    return codigo, disc


_RETENCOES = {
    'PIS': 'valor_pis', 'COFINS': 'valor_cofins', 'CSLL': 'valor_csll',
    'IRRF': 'valor_ir', 'IR': 'valor_ir', 'INSS': 'valor_inss',
}


def _valores(linhas: List[str], total_cartao: Optional[float], liquido_cartao: Optional[float],
             avisos: List[str]) -> Valores:
    """RESUMO FINANCEIRO (coluna esquerda): "Rótulo: | R$ valor" por linha."""
    servicos = liquido = None
    iss = aliquota = None
    iss_retido = False
    ret = {campo: 0.0 for campo in set(_RETENCOES.values())}
    for ln in linhas:
        m_val = re.search(r'R\$\s*(' + _MOEDA + r')\s*$', ln)
        if not m_val:
            continue
        valor = _valor_br(m_val.group(1))
        rot = ln[:m_val.start()]
        if re.search(r'Valor\s+Total\s+do\s+Servi[çc]o', rot, re.I):
            servicos = valor
        elif re.search(r'Valor\s+L[íi]quido', rot, re.I):
            liquido = valor
        elif re.match(r'\s*ISS\b', rot, re.I):
            iss = valor
            m_al = re.search(r'\((\d{1,2}(?:,\d+)?)\s*%\)', rot)
            aliquota = round(float(m_al.group(1).replace(',', '.')) / 100.0, 6) if m_al else None
            iss_retido = bool(re.search(r'Retido', rot, re.I))
        else:
            m_r = re.match(r'\s*(PIS|COFINS|CSLL|IRRF|IR|INSS)\s+Retid[oa]', rot, re.I)
            if m_r:
                ret[_RETENCOES[m_r.group(1).upper()]] += valor
            else:
                avisos.append(f"Linha do RESUMO FINANCEIRO não reconhecida ({_sem_rotulo(ln)}) - "
                              "não somada; conferir na nota")

    if servicos is None:
        servicos = total_cartao or 0.0
        avisos.append("Valor Total do Serviço não lido no RESUMO FINANCEIRO"
                      + (" - usado o do cartão do cabeçalho" if total_cartao else " - mantido 0,00")
                      + "; conferir na nota")
    elif total_cartao is not None and abs(total_cartao - servicos) > 0.005:
        avisos.append(f"Valor Total do Serviço diverge entre o cabeçalho (R$ {_br(total_cartao)}) e o "
                      f"RESUMO FINANCEIRO (R$ {_br(servicos)}) - usado o do resumo; conferir na nota")
    if liquido is None:
        liquido = liquido_cartao if liquido_cartao is not None else servicos
        avisos.append("Valor Líquido não lido no RESUMO FINANCEIRO - conferir na nota")
    elif liquido_cartao is not None and abs(liquido_cartao - liquido) > 0.005:
        avisos.append(f"Valor Líquido diverge entre o cabeçalho (R$ {_br(liquido_cartao)}) e o "
                      f"RESUMO FINANCEIRO (R$ {_br(liquido)}) - usado o do resumo; conferir na nota")

    if iss is None or aliquota is None:
        avisos.append("ISS/alíquota não lidos no RESUMO FINANCEIRO - mantidos 0; conferir na nota")
        iss, aliquota = iss or 0.0, aliquota or 0.0
    elif abs(servicos * aliquota - iss) > 0.01:
        avisos.append(f"ISS impresso (R$ {_br(iss)}) não confere com {aliquota * 100:g}% de "
                      f"R$ {_br(servicos)} - mantido o impresso; conferir na nota")

    retencoes = sum(ret.values()) + (iss if iss_retido else 0.0)
    esperado = round(servicos - retencoes, 2)
    if abs(esperado - liquido) > 0.01:
        avisos.append(f"Valor líquido impresso (R$ {_br(liquido)}) não fecha com serviço − retenções "
                      f"(R$ {_br(esperado)}) - mantidos os valores impressos; conferir na nota")

    return Valores(
        valor_servicos=servicos,
        valor_pis=ret['valor_pis'],
        valor_cofins=ret['valor_cofins'],
        valor_csll=ret['valor_csll'],
        valor_ir=ret['valor_ir'],
        valor_inss=ret['valor_inss'],
        iss_retido=iss_retido,
        valor_iss=iss,
        valor_iss_retido=iss if iss_retido else 0.0,
        base_calculo=servicos,
        aliquota=aliquota,
        valor_liquido_nfse=liquido,
    )


def _valor_abaixo(segmentos: Sequence[Segmento], rotulo: str) -> Optional[float]:
    """Valor em R$ do segmento logo ABAIXO de um rótulo sozinho no seu
    segmento (cartão "Valor Total do Serviço:" do cabeçalho, com o valor na
    linha de baixo e deslocado no x). None se não houver."""
    for y, x0, txt in segmentos:
        if not re.fullmatch(rotulo, txt, re.IGNORECASE):
            continue
        abaixo = [(y - y2, abs(x2 - x0), t2) for y2, x2, t2 in segmentos
                  if 0 < y - y2 <= 20 and abs(x2 - x0) <= 40 and re.search(r'R\$', t2)]
        if abaixo:
            m = re.search(_MOEDA, min(abaixo)[2])
            if m:
                return _valor_br(m.group(0))
    return None


def _conferir_identificador(texto: str, numero: str, cnpj_prestador: str, avisos: List[str]) -> None:
    """"Identificador Nacional" impresso em CONSULTA DA NOTA: o número da
    nota e o CNPJ do prestador devem estar contidos nele. Só confere - não é
    a chave de 50 dígitos da NFS-e Nacional (ver `sp_identificador`), então
    nunca substitui campo nenhum."""
    m = re.search(r'Identificador\s+Nacional\s*:\s*(\d{20,60})', texto, re.IGNORECASE)
    if not m:
        return
    chave = m.group(1)
    if numero != _SENTINELA_NUMERO and numero.zfill(9) not in chave:
        avisos.append(f"Número da nota ({numero}) não consta no Identificador Nacional impresso "
                      f"({chave}) - conferir na nota")
    if cnpj_prestador != _SENTINELA_DOC and cnpj_prestador not in chave:
        avisos.append(f"CNPJ do prestador ({cnpj_prestador}) não consta no Identificador Nacional "
                      f"impresso ({chave}) - conferir na nota")


# ---------------------------------------------------------------------------
# Extração
# ---------------------------------------------------------------------------

def extrair(segmentos: Sequence[Segmento], largura: float, resolver,
            validar_doc: Callable[[str], bool]) -> NotaRaizen:
    avisos: List[str] = []
    meio = largura / 2.0
    todas = _linhas(segmentos)
    esquerda = _linhas(segmentos, lambda x0: x0 < meio)
    direita = _linhas(segmentos, lambda x0: x0 >= meio)
    texto = '\n'.join(todas)

    numero, cv, emissao, competencia, liquido_cartao = _cabecalho(todas, texto, avisos)
    total_cartao = _valor_abaixo(segmentos, r'Valor\s+Total\s+do\s+Servi[çc]o\s*:?')

    tomador = _entidade('tomador', _bloco(esquerda, r'TOMADOR\s+DE\s+SERVI', r'^\s*E-?\s?mail'),
                        resolver, validar_doc, avisos)
    prestador = _entidade('prestador', _bloco(direita, r'PRESTADOR\s+DE\s+SERVI', r'^\s*E-?\s?mail'),
                          resolver, validar_doc, avisos)
    codigo, disc = _servico(todas, avisos)
    resumo = _bloco(esquerda, r'RESUMO\s+FINANCEIRO', r'Valor\s+L[íi]quido')
    valores = _valores(resumo, total_cartao, liquido_cartao, avisos)
    _conferir_identificador(texto, numero, prestador.cnpj_cpf, avisos)

    return NotaRaizen(
        numero=numero,
        codigo_verificacao=cv,
        data_emissao=emissao,
        competencia=competencia,
        prestador=prestador,
        tomador=tomador,
        discriminacao=disc,
        codigo_servico=codigo,
        valores=valores,
        avisos=avisos,
    )
