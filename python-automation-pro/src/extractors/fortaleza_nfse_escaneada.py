"""NFS-e MUNICIPAL de Fortaleza/CE ESCANEADA (`LAYOUT_FORTALEZA`, variante OCR).

Achado real 2026-12-07: NFS-e nº 1622 e nº 6386 (MEDISERVICE OPERADORA DE
PLANOS DE SAUDE S.A., sucursal Fortaleza -> SINDICATO DOS DELEGADOS DE
CARREIRA DO ESTADO, Salvador/BA, R$ 2.017,20), PDFs só imagem. O modelo é o
mesmo "PREFEITURA MUNICIPAL DE FORTALEZA / SECRETARIA MUNICIPAL DAS FINANÇAS /
NOTA FISCAL DE SERVIÇO ELETRÔNICA - NFS-e" que `LAYOUT_FORTALEZA` já lia no PDF
DIGITAL (nota nº 109), mas impresso e escaneado: é uma grade de células com
bordas e fundo cinza nos rótulos. Na leitura de página inteira o Tesseract
segmenta pelas bordas das células e perde quase todo o conteúdo (CNPJs, grade
de valores, código de verificação, data de emissão); o que sobra caía nos
extratores do layout digital (calibrados no despejo rótulo/valor do pdfminer)
e a nota saía com prestador/tomador sentinela, valores zerados, item 3115 e a
data da conversão como emissão.

Solução: as LINHAS da grade (corridas longas de pixels escuros, horizontais e
verticais) são apagadas da imagem antes do OCR (`limpar_grade`). Sem as
bordas, o Tesseract (PSM 6) lê cada linha da grade como "rótulo valor" na
mesma linha. São 3 leituras independentes (zoom 4 = principal, 3 e 5 =
auxiliares); os campos das auxiliares entram no texto da página como linhas
sintéticas `FORTMUN_AUX<n>|<campo>|<valor>` (nenhum rótulo real que o split de
notas reconheça), e cada campo é decidido por voto entre as leituras, com
conferências estruturais:

- chave de acesso (50 dígitos, padrão NFS-e Nacional: cMun 2304400 | 1 |
  tpInsc | CNPJ | nNFSe(13) | AAMM | 0 + 8 primeiros dígitos do código de
  verificação | DV - relação confirmada nas duas notas reais): número da nota,
  CNPJ do prestador, mês da emissão e o código de verificação são conferidos
  contra ela;
- CNPJ pelo dígito verificador;
- ISS = Base x Alíquota; Líquido = Serviços - retenções; soma das retenções
  federais = "(-) Retenções Federais".

O que nenhuma leitura sustenta fica em sentinela + aviso, nunca inventado.
Funções puras sobre texto (testáveis sem PDF), exceto `ler_pagina`, que faz o
OCR.
"""

from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime
from typing import Callable, Dict, List, Optional, Tuple

from ..models.nfse_models import Endereco, Entidade, Valores

CODIGO_IBGE_FORTALEZA = '2304400'
MARCADOR = 'FORTMUN_LEITURA_SEM_GRADE'
_PREFIXO_AUX = 'FORTMUN_AUX'

_SENTINELA_DOC = '00000000000000'
_SENTINELA_NUMERO = '00000000'
_SENTINELA_CODIGO_VERIFICACAO = 'XXXX-XXXX'
_DISCRIMINACAO_PADRAO = 'Serviços prestados conforme nota fiscal.'

_JANELA_CABECALHO = 600
_MOEDA = r'\d{1,3}(?:\.\d{3})*,\d{2}'
_DOC = r'\d{2}\.?\d{3}\.?\d{3}\s*/\s*\d{4}\s*-?\s*\d{2}'
# Separadores de célula que sobram como ruído: "|", "[", "]", "!".
_SEP = r'[\s|\[\]!:]*'

# Zoom da leitura principal e das auxiliares; limiar de "pixel escuro".
_ZOOM_PRINCIPAL = 4.0
_ZOOMS_AUX = (3.0, 5.0)
_LIMIAR_ESCURO = 140


# ---------------------------------------------------------------------------
# Detecção
# ---------------------------------------------------------------------------

def eh_template(texto: str) -> bool:
    """Cabeçalho do modelo municipal no topo: prefeitura + secretaria + título
    "NOTA FISCAL DE SERVIÇO ELETRÔNICA". A DANFSe (padrão nacional) emitida
    em Fortaleza não imprime a Secretaria nem esse título - não casa."""
    if not texto:
        return False
    topo = texto[:_JANELA_CABECALHO]
    return bool(
        re.search(r'PREFEITURA\s+MUNICIPAL\s+DE\s+FORTALEZA', topo, re.IGNORECASE)
        and re.search(r'SECRETARIA\s+MUNICIPAL\s+DAS\s+FINAN[ÇC]AS', topo, re.IGNORECASE)
        and re.search(r'NOTA\s+FISCAL\s+DE\s+SERVI[ÇC]O\s+ELETR[ÔO]NICA', topo, re.IGNORECASE))


def eh_leitura_sem_grade(texto: str) -> bool:
    """Texto produzido por `ler_pagina` (marcador sintético no início)."""
    return bool(texto) and texto.lstrip().startswith(MARCADOR) and eh_template(
        texto.lstrip()[len(MARCADOR):])


# ---------------------------------------------------------------------------
# OCR
# ---------------------------------------------------------------------------

def _corridas(escuro, minimo: int):
    """Máscara dos pixels em corridas horizontais de escuros >= `minimo`."""
    import numpy as np
    saida = np.zeros_like(escuro)
    for i in np.flatnonzero(escuro.sum(axis=1) >= minimo):
        linha = escuro[i].astype(np.int8)
        bordas = np.flatnonzero(np.diff(np.concatenate(([0], linha, [0]))))
        for ini, fim in zip(bordas[::2], bordas[1::2]):
            if fim - ini >= minimo:
                saida[i, ini:fim] = True
    return saida


def _fundo_branco(a, raio: int):
    """Pixels cuja vizinhança (janela quadrada de `raio`) é ao menos 30%
    papel branco (> 235): células de VALOR. Rótulos e faixas de título têm
    fundo cinza e ficam de fora."""
    import numpy as np
    claro = (a > 235).astype(np.int32)
    ii = np.pad(claro, ((1, 0), (1, 0))).cumsum(0).cumsum(1)
    alt, larg = a.shape
    y0 = np.clip(np.arange(alt) - raio, 0, alt)
    y1 = np.clip(np.arange(alt) + raio + 1, 0, alt)
    x0 = np.clip(np.arange(larg) - raio, 0, larg)
    x1 = np.clip(np.arange(larg) + raio + 1, 0, larg)
    soma = ii[y1][:, x1] - ii[y0][:, x1] - ii[y1][:, x0] + ii[y0][:, x0]
    area = (y1 - y0)[:, None] * (x1 - x0)[None, :]
    return soma > 0.3 * area


def limpar_grade(img_cinza, zoom: float, limiar: int = _LIMIAR_ESCURO):
    """Apaga as bordas da grade - corridas de escuros (< `limiar`) com 25 pt
    ou mais, horizontais e verticais (nenhum caractere do modelo tem traço
    tão longo), dilatadas em 1 px - e o fundo cinza dos rótulos/títulos
    (binarizados em `limiar`). Nas células de valor (fundo branco) os tons de
    cinza são PRESERVADOS: binarizar ali afina os dígitos e o Tesseract passa
    a ler "6" como "5" (achado nas duas notas reais: "3663" -> "3553")."""
    import numpy as np
    from PIL import Image
    a = np.asarray(img_cinza.convert('L'))
    escuro = a < limiar
    minimo = int(zoom * 25)
    linhas = _corridas(escuro, minimo) | _corridas(escuro.T, minimo).T
    dil = linhas.copy()
    dil[1:, :] |= linhas[:-1, :]
    dil[:-1, :] |= linhas[1:, :]
    dil[:, 1:] |= linhas[:, :-1]
    dil[:, :-1] |= linhas[:, 1:]
    binario = np.where(escuro, 0, 255)
    saida = np.where(dil, 255, np.where(_fundo_branco(a, int(zoom * 6)), a, binario))
    return Image.fromarray(saida.astype(np.uint8))


def _ler(page, angulo: int, zoom: float) -> str:
    import io

    import pymupdf
    import pytesseract
    from PIL import Image
    pix = page.get_pixmap(matrix=pymupdf.Matrix(zoom, zoom))
    img = Image.open(io.BytesIO(pix.tobytes('png'))).convert('L')
    if angulo:
        img = img.rotate(-angulo, expand=True, fillcolor=255)
    return pytesseract.image_to_string(limpar_grade(img, zoom), lang='por', config='--psm 6')


def ler_pagina(page, angulo: int = 0) -> str:
    """Leitura principal sem grade (zoom 4) + campos das leituras auxiliares
    (zoom 3 e 5) como linhas sintéticas. '' se a leitura principal não
    reconhecer o modelo (quem chama mantém a leitura de página inteira)."""
    principal = _ler(page, angulo, _ZOOM_PRINCIPAL)
    if not (eh_template(principal) and re.search(r'DADOS\s+DO\s+PRESTADOR', principal, re.IGNORECASE)):
        return ''
    linhas = [MARCADOR, principal.strip()]
    for n, zoom in enumerate(_ZOOMS_AUX, start=1):
        try:
            aux = _ler(page, angulo, zoom)
        except Exception:  # noqa: BLE001 - leitura auxiliar é opcional
            continue
        for campo, valor in campos_leitura(aux).items():
            if valor:
                linhas.append(f"{_PREFIXO_AUX}{n}|{campo}|{valor}")
    return '\n'.join(linhas) + '\n'


# ---------------------------------------------------------------------------
# Campos de UMA leitura
# ---------------------------------------------------------------------------

def _colapsa(s: Optional[str]) -> str:
    return re.sub(r'\s+', ' ', s or '').strip()


def _limpa_celula(s: Optional[str]) -> str:
    """Tira separadores de célula e aspas/ruído das pontas."""
    return _colapsa(re.sub(r'^[\s|\[\]!“”"\'*.,;:=-]+|[\s|\[\]!“”"\'*;:=-]+$', '', s or ''))


def _linha(bloco: str, rotulo: str) -> Optional[str]:
    """Resto da linha depois do rótulo (sem os separadores)."""
    m = re.search(rotulo + _SEP + r'([^\n]*)', bloco, re.IGNORECASE)
    return m.group(1) if m else None


def _blocos(texto: str) -> Tuple[str, str, str, str]:
    """(cabeçalho, prestador, tomador, resto)."""
    m_p = re.search(r'DADOS\s+DO\s+PRESTADOR', texto, re.IGNORECASE)
    m_t = re.search(r'DADOS\s+DO\W{0,2}TOMADOR', texto, re.IGNORECASE)
    m_d = re.search(r'DISCRIMINA[ÇC][ÃA]O\s+DOS\s+SERVI', texto, re.IGNORECASE)
    if not (m_p and m_t and m_t.start() > m_p.end()):
        return texto, '', '', texto
    fim_t = m_d.start() if m_d and m_d.start() > m_t.end() else len(texto)
    return (texto[:m_p.start()], texto[m_p.end():m_t.start()],
            texto[m_t.end():fim_t], texto[fim_t:])


def _campos_entidade(bloco: str, pref: str) -> Dict[str, str]:
    c: Dict[str, str] = {}
    v = _linha(bloco, r'Raz[ãa]o\s+Soci\w*\s*/\s*Nome')
    if v:
        c[pref + 'razao'] = _limpa_celula(v)
    m = re.search(r'(' + _DOC + r')', bloco)
    if m:
        c[pref + 'cnpj'] = re.sub(r'\D', '', m.group(1))
    v = _linha(bloco, r'Insc\w*\s+Municipal')
    if v:
        m = re.match(r'(\d[\d.\-/]{2,})', v.strip())
        if m:
            c[pref + 'im'] = re.sub(r'\D', '', m.group(1))
    m = re.search(r'Munic\S*' + _SEP + r'([A-ZÀ-Ú][A-ZÀ-Ú .\']+?)\s*-\s*([A-Z]{2})\b', bloco)
    if m:
        c[pref + 'municipio'] = f"{_colapsa(m.group(1))} - {m.group(2)}"
    v = _linha(bloco, r'Endere\S*\s+e\s+CEP')
    if v:
        c[pref + 'endereco'] = _limpa_celula(v)
    v = _linha(bloco, r'Complemento')
    if v is not None:
        compl = re.split(r'[|\[\s]*Te\w{2,5}one', v, maxsplit=1, flags=re.IGNORECASE)[0]
        compl = _limpa_celula(compl)
        if compl:
            c[pref + 'complemento'] = compl
        m = re.search(r'\(\s*(\d{2})\s*\)\s*(\d{4,5})\s*-?\s*(\d{4})\b', v)
        if m:
            c[pref + 'telefone'] = ''.join(m.groups())
        m = re.search(r'E-?\s?ma\w{1,2}\W*(.*)$', v, re.IGNORECASE)
        if m:
            email = _email(m.group(1))
            if email:
                c[pref + 'email'] = email
    return c


def _email(raw: str) -> Optional[str]:
    """"dependencia O bradescoseguros.co" -> "dependencia@bradescoseguros.co".
    O "@" sai como "O"/"o"/"0"/"d"/"Q"/"&" solto entre espaços ou some.
    Só aceita quando a parte depois do separador tem cara de domínio."""
    s = _colapsa(raw).strip('|[] ')
    m = re.fullmatch(r'([a-z0-9._-]+)\s*(?:@|&|\s[O0odQ]\s|\s)\s*([a-z0-9-]+(?:\.[a-z0-9-]+)+)', s)
    if not m:
        return None
    return f"{m.group(1)}@{m.group(2)}"


def _moeda_apos(texto: str, rotulo: str) -> Optional[str]:
    m = re.search(rotulo + r'[\s|\[\]!:R$S]{0,8}(' + _MOEDA + r')(?!\d)', texto, re.IGNORECASE)
    return m.group(1) if m else None


def campos_leitura(texto: str) -> Dict[str, str]:
    """Campos crus (texto) de uma leitura sem grade. Chaves ausentes = não
    lido nesta leitura."""
    c: Dict[str, str] = {}
    if not texto:
        return c
    # Só o corpo real: as linhas sintéticas das leituras auxiliares ficam fora.
    texto = '\n'.join(l for l in texto.splitlines() if not l.startswith(_PREFIXO_AUX))
    cab, prest, tom, resto = _blocos(texto)

    m = re.search(r'ELETR[ÔO]NICA\s*-\s*NFS-?e[\s|]*(\d{1,15})\s*$', cab, re.IGNORECASE | re.MULTILINE)
    if m:
        c['numero'] = m.group(1)
    m = re.search(r'Emiss[ãa]o' + _SEP + r'(\d{2}/\d{2}/\d{4})\s+(\d{2}:\d{2}:\d{2})', cab, re.IGNORECASE)
    if m:
        c['emissao'] = f"{m.group(1)} {m.group(2)}"
    m = re.search(r'Compet[êe]ncia' + _SEP + r'(\d{2}/\d{4})\b', cab, re.IGNORECASE)
    if m:
        c['competencia'] = m.group(1)
    m = re.search(r'Verifica\S*' + _SEP + r'(\d{9})\b', cab, re.IGNORECASE)
    if m:
        c['codigo'] = m.group(1)
    m = re.search(r'Acesso' + _SEP + r'([\d ]{45,60})', cab, re.IGNORECASE)
    if not m:
        m = re.search(r'^\s*([\d ]{48,60})\s*$', cab, re.MULTILINE)
    if m:
        c['chave'] = re.sub(r'\D', '', m.group(1))

    c.update(_campos_entidade(prest, 'p_'))
    c.update(_campos_entidade(tom, 't_'))

    m = re.search(r'^[^\n]*DISCRIMINA[ÇC][ÃA]O\s+DOS\s+SERVI[^\n]*\n([\s\S]*?)^[^\n]*C[ÓO]DIGO\s+DE\s+ATIVIDADE',
                  resto, re.IGNORECASE | re.MULTILINE)
    if m:
        disc = _limpa_celula(' '.join(_limpa_celula(l) for l in m.group(1).splitlines() if l.strip()))
        if disc:
            c['discriminacao'] = disc
    m = re.search(r'^\W*(\d{1,2})\s*[.,]\s*(\d{2})\s*[/|!1Il]\s*(\d{9})\s*-\s*([^\n]+)', resto, re.MULTILINE)
    if m:
        c['atividade'] = f"{int(m.group(1))}.{m.group(2)}|{m.group(3)}|{_limpa_celula(m.group(4))}"

    for campo, rot in (('pis', r'\bPIS'), ('cofins', r'COFINS'), ('ir', r'\bIR\s*\(\s*R\s*[$S]\s*\)'),
                       ('inss', r'INSS\s*\(\s*R\s*[$S]\s*\)'), ('csrf', r'CSRF\s*\(\s*R\s*[$S]\s*\)')):
        m = re.search(rot + r'[\s|\[\]!]*(\S+)', resto, re.IGNORECASE)
        if m and re.fullmatch(_MOEDA, m.group(1)):
            c[campo] = m.group(1)
    for campo, rot in (('servicos', r'Valor\s+dos\s+Servi\w+'), ('ret_federais', r'Reten[çc][õo]es\s+Federais'),
                       ('base', r'Base\s+de\s+C\w+'), ('iss', r'Valor\s+do\s+ISS'),
                       ('liquido', r'Valor\s+L[íi]quido'), ('iss_retido', r'\bRetido')):
        v = _moeda_apos(resto, rot)
        if v:
            c[campo] = v
    m = re.search(r'Al[íi]quota\W{0,6}(\d{1,2},\d{2})(?!\d)', resto, re.IGNORECASE)
    if m:
        c['aliquota'] = m.group(1)
    m = re.search(r'ISS\s+a\s+reter([^\n]*)', resto, re.IGNORECASE)
    if m:
        marcados = re.findall(r'\(\s*[Xx]\s*\)\s*(Sim|N[ãa]o)', m.group(1), re.IGNORECASE)
        if len(marcados) == 1:
            c['iss_reter'] = 'S' if marcados[0].lower() == 'sim' else 'N'
    # Opção Simples Nacional / Regime especial: o valor da célula sai na
    # linha SEGUINTE à do rótulo (a grade tem 2 linhas por célula).
    m = re.search(r'Simples\s+Nacional[^\n]*\n[^\n]*?\b([12])\s*-\s*(Sim|N[ãa]o)\b', resto, re.IGNORECASE)
    if m:
        c['simples'] = 'S' if m.group(2).lower() == 'sim' else 'N'
    m = re.search(r'Regime\s+especial[^\n]*\n[^\n]*?\b(\d)\s*-\s*[A-Za-zÀ-ú]{4,}', resto, re.IGNORECASE)
    if m:
        c['regime'] = m.group(1)
    return c


def _campos_aux(texto: str) -> List[Dict[str, str]]:
    leituras: Dict[str, Dict[str, str]] = {}
    for m in re.finditer(r'^' + _PREFIXO_AUX + r'(\d+)\|(\w+)\|(.*)$', texto, re.MULTILINE):
        leituras.setdefault(m.group(1), {})[m.group(2)] = m.group(3).strip()
    return [leituras[k] for k in sorted(leituras)]


# ---------------------------------------------------------------------------
# Votação e conferências
# ---------------------------------------------------------------------------

def _votar(cands: List[Optional[str]], chave=lambda v: v) -> Tuple[Optional[str], int]:
    """Valor mais lido (comparado por `chave`) e quantas leituras o deram.
    Empate -> o da leitura principal (1ª), se estiver entre os empatados."""
    validos = [c for c in cands if c]
    if not validos:
        return None, 0
    cont = Counter(chave(c) for c in validos)
    topo = max(cont.values())
    empatados = {k for k, n in cont.items() if n == topo}
    for c in validos:  # ordem: principal primeiro
        if chave(c) in empatados:
            return c, topo
    return validos[0], topo


def _confirmado(cands: List[Optional[str]], chave=lambda v: v) -> Optional[str]:
    """Valor votado só se ao menos duas leituras concordam; senão None."""
    valor, n = _votar(cands, chave)
    return valor if n >= 2 else None


def dv_cnpj_ok(cnpj: str) -> bool:
    if not re.fullmatch(r'\d{14}', cnpj or '') or len(set(cnpj)) == 1:
        return False
    def dv(base: str) -> int:
        pesos = list(range(len(base) - 7, 1, -1)) + list(range(9, 1, -1))
        s = sum(int(d) * p for d, p in zip(base, pesos))
        r = s % 11
        return 0 if r < 2 else 11 - r
    return dv(cnpj[:12]) == int(cnpj[12]) and dv(cnpj[:13]) == int(cnpj[13])


@dataclass
class Chave:
    digitos: str
    cnpj: str
    numero: str
    aamm: str
    codigo8: str


def decodificar_chave(raw: Optional[str]) -> Optional[Chave]:
    """Chave de 50 dígitos que começa no cMun de Fortaleza; tolera dígito
    espúrio colado à esquerda (borda de célula lida como "2")."""
    if not raw:
        return None
    i = raw.find(CODIGO_IBGE_FORTALEZA + '1')
    if i < 0 or len(raw) - i < 50:
        return None
    d = raw[i:i + 50]
    cnpj = d[9:23]
    if d[8] != '2' or not dv_cnpj_ok(cnpj) or not re.fullmatch(r'\d{2}(0[1-9]|1[0-2])', d[36:40]):
        return None
    return Chave(digitos=d, cnpj=cnpj, numero=str(int(d[23:36])), aamm=d[36:40], codigo8=d[41:49])


def _valor_br(s: str) -> float:
    return float(s.replace('.', '').replace(',', '.'))


def _br(x: float) -> str:
    return f"{x:,.2f}".replace(',', '#').replace('.', ',').replace('#', '.')


def _data(s: Optional[str]) -> Optional[datetime]:
    if not s:
        return None
    try:
        return datetime.strptime(s, '%d/%m/%Y %H:%M:%S')
    except ValueError:
        return None


# ---------------------------------------------------------------------------
# Resultado
# ---------------------------------------------------------------------------

@dataclass
class NotaFortaleza:
    numero: str
    codigo_verificacao: str
    data_emissao: datetime
    competencia: datetime
    prestador: Entidade
    tomador: Entidade
    discriminacao: str
    codigo_servico: str
    codigo_cnae: Optional[str]
    valores: Valores
    optante_simples: bool = False
    regime_especial: Optional[str] = None
    incentivador_cultural: bool = False
    avisos: List[str] = field(default_factory=list)


def separar_endereco(raw: Optional[str]) -> Tuple[str, str, Optional[str], str, str]:
    """"AV WASHINGTON SOARES,3663 - EDSON QUEIROZ CEP:60.811-341" ->
    (logradouro, número, complemento, bairro, CEP). Formato do modelo:
    "<logradouro>, <número>[ , <complemento>] - <bairro> CEP: <cep>"; a
    vírgula antes do número às vezes some no OCR."""
    s = _colapsa(raw)
    cep = ''
    m = re.search(r'\s*CEP\W*(\d{2}\.?\d{3}\s*-?\s*\d{3})\s*$', s, re.IGNORECASE)
    if m:
        cep = re.sub(r'\D', '', m.group(1))
        s = s[:m.start()]
    m = re.match(r'^(.*?)\s*-\s*([^-]+)$', s)
    bairro = 'Não informado'
    if m:
        s, bairro = m.group(1).strip(), m.group(2).strip()
    m = re.match(r'^(.*?)(?:\s*,\s*|\s+)(\d+[A-Za-z]?|S\s*/\s*N)\s*(?:,\s*(.*))?$', s, re.IGNORECASE)
    if not m:
        return s or 'Não informado', 'S/N', None, bairro, cep
    return m.group(1).strip(' ,'), re.sub(r'\s', '', m.group(2)).upper(), (m.group(3) or '').strip(' ,') or None, bairro, cep


def _chave_endereco(raw: str) -> str:
    return '|'.join(re.sub(r'[^0-9A-Z]', '', str(x).upper()) for x in separar_endereco(raw))


def _entidade(papel: str, pref: str, leituras: List[Dict[str, str]], resolver,
              validar_doc: Callable[[str], bool], avisos: List[str],
              cnpj_chave: Optional[str] = None) -> Entidade:
    eh_prest = papel == 'prestador'

    def cands(campo):
        return [l.get(pref + campo) for l in leituras]

    def norm_txt(v):
        return re.sub(r'[^0-9A-Z]', '', v.upper())

    razao, n = _votar(cands('razao'), norm_txt)
    if not razao:
        razao = 'Prestador Não Identificado' if eh_prest else 'Tomador Não Identificado'
        avisos.append(f"Razão social do {papel} não lida - conferir na nota")
    elif n < 2:
        avisos.append(f"Razão social do {papel} sem concordância entre as leituras do OCR "
                      f"(\"{razao}\") - conferir na nota")

    validos = [c for c in cands('cnpj') if c and validar_doc(c)]
    if cnpj_chave and eh_prest:
        validos = [c for c in validos if c == cnpj_chave] or ([cnpj_chave] if not validos else validos)
    doc, _ = _votar(validos)
    if not doc:
        doc = _SENTINELA_DOC
        avisos.append(f"CNPJ/CPF do {papel} não lido com dígito verificador válido - mantido como "
                      f"sentinela {_SENTINELA_DOC}; conferir na nota")
    elif eh_prest and cnpj_chave and doc != cnpj_chave:
        avisos.append(f"CNPJ do prestador ({doc}) diverge do CNPJ da chave de acesso ({cnpj_chave}) - "
                      "conferir na nota")

    im = _confirmado(cands('im'))

    municipio, uf = '', ''
    mun, _ = _votar(cands('municipio'), norm_txt)
    if mun:
        municipio, uf = (x.strip() for x in mun.rsplit('-', 1))
    if eh_prest and not municipio:
        municipio, uf = 'FORTALEZA', 'CE'
        avisos.append("Município do prestador não lido - assumido Fortaleza/CE (prefeitura emissora); "
                      "conferir na nota")
    if municipio and uf:
        codigo = resolver.extract_and_validate(municipio, uf, city_hint=municipio)
    else:
        avisos.append(f"Município/UF do {papel} não lidos - conferir o código IBGE na nota")
        codigo = resolver.extract_and_validate('Não informado', resolver.default_uf)

    end_raw, n = _votar(cands('endereco'), _chave_endereco)
    if end_raw:
        logradouro, numero, compl_end, bairro, cep = separar_endereco(end_raw)
        if n < 2:
            avisos.append(f"Endereço do {papel} sem concordância entre as leituras do OCR "
                          f"(\"{end_raw}\") - conferir na nota")
    else:
        logradouro, numero, compl_end, bairro, cep = 'Não informado', 'S/N', None, 'Não informado', ''
        avisos.append(f"Endereço do {papel} não lido - conferir na nota")
    if len(cep) != 8:
        cep = '00000000'
    # Campos acessórios: só com duas leituras concordantes (um dígito trocado
    # num telefone/e-mail não tem conferência possível - melhor vazio).
    compl = _confirmado(cands('complemento'), norm_txt)
    telefone = _confirmado(cands('telefone'))
    email = _confirmado(cands('email'))

    return Entidade(
        cnpj_cpf=doc,
        inscricao_municipal=im,
        razao_social=razao,
        email=email,
        telefone=telefone,
        endereco=Endereco(
            logradouro=logradouro or 'Não informado',
            numero=numero,
            complemento=compl or compl_end,
            bairro=bairro,
            codigo_municipio=codigo,
            municipio=municipio or None,
            uf=uf or resolver.default_uf,
            cep=cep,
        ),
    )


def _valores(leituras: List[Dict[str, str]], avisos: List[str]) -> Valores:
    def moeda(campo) -> Tuple[Optional[float], int]:
        v, n = _votar([l.get(campo) for l in leituras])
        return (_valor_br(v) if v else None), n

    serv, _ = moeda('servicos')
    base, _ = moeda('base')
    aliq_raw, _ = _votar([l.get('aliquota') for l in leituras])
    aliq_pct = _valor_br(aliq_raw) if aliq_raw else None
    iss, _ = moeda('iss')
    liquido, _ = moeda('liquido')

    if serv is None:
        serv = base if base is not None else 0.0
        avisos.append("Valor dos Serviços não lido - " + (
            f"usada a Base de Cálculo (R$ {_br(serv)})" if base is not None else "mantido 0,00") +
            "; conferir na nota")
    if base is None:
        base = serv
        avisos.append("Base de Cálculo não lida - usado o Valor dos Serviços; conferir na nota")
    aliquota = (aliq_pct or 0.0) / 100
    if aliquota > 0.05 + 1e-9:
        avisos.append(f"Alíquota lida {_br(aliquota * 100)}% acima do teto legal de 5% "
                      "(LC 116/2003 art. 8º) - erro de leitura, mantida 0,00; conferir na nota")
        aliquota = 0.0
    if aliq_pct is None:
        avisos.append("Alíquota não lida - mantida 0,00; conferir na nota")
    if iss is None:
        iss = 0.0
        avisos.append("Valor do ISS não lido - mantido 0,00; conferir na nota")
    elif aliquota and abs(round(base * aliquota, 2) - iss) > 0.011:
        avisos.append(f"Valor do ISS impresso (R$ {_br(iss)}) não fecha com Base x Alíquota "
                      f"(R$ {_br(base)} x {_br(aliquota * 100)}%) - mantido o impresso; conferir na nota")

    # Retenções federais: células individuais conferidas contra o total
    # "(-) Retenções Federais". Célula ilegível só vira 0,00 quando o total
    # impresso já fecha com as legíveis (o resto, não negativo, só pode ser 0).
    ret = {k: moeda(k)[0] for k in ('pis', 'cofins', 'ir', 'inss', 'csrf')}
    total_fed, _ = moeda('ret_federais')
    legiveis = round(sum(v for v in ret.values() if v is not None), 2)
    faltando = [k.upper() for k, v in ret.items() if v is None]
    if faltando:
        if total_fed is not None and abs(total_fed - legiveis) <= 0.011:
            ret = {k: (v if v is not None else 0.0) for k, v in ret.items()}
        else:
            avisos.append(f"Retenções federais ilegíveis ({', '.join(faltando)}) - mantidas 0,00; "
                          "conferir na nota")
            ret = {k: (v or 0.0) for k, v in ret.items()}
    elif total_fed is not None and abs(total_fed - legiveis) > 0.011:
        avisos.append(f"Soma das retenções federais (R$ {_br(legiveis)}) diverge de \"(-) Retenções "
                      f"Federais\" (R$ {_br(total_fed)}) - mantidas as células; conferir na nota")

    reter, _ = _votar([l.get('iss_reter') for l in leituras])
    iss_ret_val, _ = moeda('iss_retido')
    if reter is None:
        avisos.append("Marcação \"ISS a reter\" não lida - ISS tratado como não retido; conferir na nota")
    iss_retido = reter == 'S'
    valor_iss_retido = (iss_ret_val if iss_ret_val else iss) if iss_retido else 0.0

    calculado = round(serv - sum(ret.values()) - valor_iss_retido, 2)
    if liquido is None:
        liquido = calculado
    elif abs(liquido - calculado) > 0.011:
        avisos.append(f"Valor Líquido impresso (R$ {_br(liquido)}) não fecha com Serviços - retenções "
                      f"(R$ {_br(calculado)}) - mantido o impresso; conferir na nota")
    return Valores(
        valor_servicos=serv,
        valor_pis=ret['pis'],
        valor_cofins=ret['cofins'],
        valor_inss=ret['inss'],
        valor_ir=ret['ir'],
        valor_contribuicoes_sociais_retidas=ret['csrf'],
        base_calculo=base,
        aliquota=aliquota,
        valor_iss=iss,
        iss_retido=iss_retido,
        valor_iss_retido=valor_iss_retido,
        valor_liquido_nfse=liquido,
    )


def extrair(texto: str, resolver, validar_doc: Callable[[str], bool]) -> NotaFortaleza:
    avisos: List[str] = []
    leituras = [campos_leitura(texto)] + _campos_aux(texto)

    def cands(campo):
        return [l.get(campo) for l in leituras]

    # Chave de acesso: estruturalmente válida (cMun, CNPJ com DV) e votada.
    chaves = [decodificar_chave(c) for c in cands('chave')]
    chave_dig, n_chave = _votar([c.digitos for c in chaves if c])
    chave = decodificar_chave(chave_dig) if chave_dig else None

    numero_lido, n_num = _votar(cands('numero'))
    if chave and (n_chave >= 2 or chave.numero == numero_lido):
        numero = chave.numero
        if numero_lido and numero_lido != numero:
            avisos.append(f"Número lido no cabeçalho ({numero_lido}) difere do número da chave de acesso "
                          f"({numero}) - usado o da chave; conferir na nota")
    elif numero_lido and n_num >= 2:
        numero = numero_lido
        chave = None
    else:
        numero = _SENTINELA_NUMERO
        chave = None
        avisos.append(f"Número da nota não confirmado por duas leituras nem pela chave de acesso - "
                      f"mantido como sentinela {_SENTINELA_NUMERO}; conferir na nota")

    # Emissão: data+hora válidas; com chave, o AAMM da chave decide.
    datas = [d for d in cands('emissao') if _data(d)]
    if chave:
        datas = [d for d in datas if _data(d).strftime('%y%m') == chave.aamm]
    emissao_raw, n_emi = _votar(datas)
    emissao = _data(emissao_raw) if emissao_raw and (chave or n_emi >= 2) else None

    comp_raw, n_comp = _votar([c for c in cands('competencia') if re.fullmatch(r'(0[1-9]|1[0-2])/\d{4}', c or '')])
    competencia = None
    if comp_raw:
        mes, ano = comp_raw.split('/')
        competencia = datetime(int(ano), int(mes), 1)
        ref = emissao
        if ref and not (0 <= (ref.year - competencia.year) * 12 + ref.month - competencia.month <= 12):
            avisos.append(f"Competência lida ({comp_raw}) incompatível com a emissão - usado o mês da "
                          "emissão; conferir na nota")
            competencia = None
    if emissao is None:
        emissao = competencia or datetime.now()
        avisos.append("Data de emissão não confirmada pelas leituras - usada a " + (
            "competência" if competencia else "data atual") + "; conferir na nota")
    if competencia is None:
        competencia = datetime(emissao.year, emissao.month, 1)
        if not comp_raw:
            avisos.append("Competência não lida - usado o mês da emissão; conferir na nota")

    codigos = [c for c in cands('codigo') if c]
    if chave:
        codigos = [c for c in codigos if c[:8] == chave.codigo8]
        codigo, _ = _votar(codigos)
    else:
        codigo, n_cod = _votar(codigos)
        codigo = codigo if n_cod >= 2 else None
    if not codigo:
        codigo = _SENTINELA_CODIGO_VERIFICACAO
        avisos.append("Código de Verificação não confirmado (nenhuma leitura bate com a chave de acesso "
                      "ou com outra leitura) - mantido como sentinela; conferir na nota")

    prestador = _entidade('prestador', 'p_', leituras, resolver, validar_doc, avisos,
                          cnpj_chave=chave.cnpj if chave else None)
    tomador = _entidade('tomador', 't_', leituras, resolver, validar_doc, avisos)

    disc, _ = _votar(cands('discriminacao'), lambda v: re.sub(r'[^0-9A-Z]', '', v.upper()))
    if not disc:
        disc = _DISCRIMINACAO_PADRAO
        avisos.append("Discriminação dos serviços não lida - texto genérico; conferir na nota")

    codigo_servico, codigo_cnae = '0000', None
    ativ, _ = _votar(cands('atividade'))
    if ativ:
        item, cod_mun, _desc = ativ.split('|', 2)
        grupo, sub = item.split('.')
        if 1 <= int(grupo) <= 40:
            codigo_servico = grupo.zfill(2) + sub
        # O código municipal de 9 dígitos é a subclasse CNAE (7) + 2 dígitos
        # do desdobramento de Fortaleza ("655020001" = 6550-2/00).
        codigo_cnae = cod_mun[:7]
    if codigo_servico == '0000':
        avisos.append("Item da lista de serviço (LC 116) não lido - mantido \"0000\"; "
                      "classificar o serviço manualmente")

    valores = _valores(leituras, avisos)
    simples, _ = _votar(cands('simples'))
    optante = simples == 'S'
    regime, _ = _votar(cands('regime'))
    regime = regime if regime and regime != '0' else None

    return NotaFortaleza(
        numero=numero,
        codigo_verificacao=codigo,
        data_emissao=emissao,
        competencia=competencia,
        prestador=prestador,
        tomador=tomador,
        discriminacao=disc,
        codigo_servico=codigo_servico,
        codigo_cnae=codigo_cnae,
        valores=valores,
        optante_simples=optante,
        regime_especial=regime,
        avisos=avisos,
    )
