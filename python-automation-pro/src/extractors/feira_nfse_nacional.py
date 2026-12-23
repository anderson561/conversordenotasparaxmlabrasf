"""Helpers do template "NFS-e de Feira de Santana/BA com chave NFS-e Nacional".

Template tratado: foto de celular (PDF sem texto digital) da NOTA FISCAL DE
SERVICOS ELETRONICA da Prefeitura de Feira de Santana/BA com o cabecalho
"Departamento de Administracao Tributaria", "Periodo de Competencia",
"Exigibilidade do ISS" e a linha "NFS-e Nacional: <chave de 50 digitos>" em
"INFORMACOES COMPLEMENTARES". Achado real 2026-10-05 (cruz e cruz.pdf).

Tudo aqui e funcao pura sobre texto (testavel sem OCR) exceto
`recortar_template`, que faz os recortes dedicados via Tesseract e devolve
linhas SINTETICAS `FEIRANAC_*` para o extrator costurar no corpo da nota
(nunca o texto de um re-OCR inteiro: ver familia 3 da memoria de padroes OCR).

Principio de integridade fiscal: onde a borda da foto cortou o dado e nada o
autoverifica (checksum de CNPJ, chave de acesso), o campo fica em sentinela +
aviso, nunca num valor plausivel fabricado.
"""

from __future__ import annotations

import difflib
import io
import itertools
import logging
import os
import re
import unicodedata
from collections import Counter
from typing import Dict, List, Optional, Sequence, Tuple

logger = logging.getLogger(__name__)

COD_IBGE_FEIRA = '2910800'
MUNICIPIO_FEIRA = 'Feira de Santana'
UF_FEIRA = 'BA'

UFS_BRASIL = frozenset(
    'AC AL AM AP BA CE DF ES GO MA MG MS MT PA PB PE PI PR RJ RN RO RR RS SC SE SP TO'.split())

# Contrapartes cuja identidade o USUARIO confirmou em conversa (nao e
# heuristica de OCR). So e consultada quando a propria nota fornece evidencia
# independente: o sufixo de CNPJ lido (dentre as completacoes validas por
# checksum, esta tem de estar) e o fim do nome lido. Formato:
# cnpj -> (razao social correta, regex do nome como a foto cortada o mostra).
CONTRAPARTES_CONFIRMADAS: Dict[str, Tuple[str, str]] = {
    # Nome com o inicio cortado pela borda da foto ("TAVIMANA"/"RAVIMANA");
    # CNPJ com os 2 primeiros digitos fora do enquadramento e o 3o cortado.
    '04904636000119': ('SARAVIMANA PATRIMONIAL LTDA', r'VIMANA\s+PATRIMONIAL\s+LTDA'),
}

_TIPOS_VIA = (
    'RUA', 'AVENIDA', 'AV', 'ALAMEDA', 'TRAVESSA', 'TV', 'PRACA', 'PRAÇA', 'PCA', 'ESTRADA',
    'EST', 'RODOVIA', 'ROD', 'LARGO', 'LOTEAMENTO', 'LOT', 'VIA', 'BECO', 'VILA', 'CONJUNTO',
    'CONJ', 'QUADRA', 'FAZENDA', 'SITIO', 'SÍTIO', 'PARQUE', 'CAMINHO', 'BR', 'LADEIRA',
    # "R" = Rua abreviada ("R Z EVANGELINA SIQUEIRA DIAS", tomador das NFS-e
    # INFRATECH nº 2026000001150/1151). A borda que corta "RUA" deixa o FIM
    # da palavra ("UA"), nunca o "R" sozinho.
    'R',
)

_MARCAS_TEMPLATE = (
    r'Reg\.?\s*Especial\s+Tributa',
    r'Munic[ií]pio\s+de\s+Presta',
    r'Per[ií]odo\s+de\s+Compet',
    r'Exig[ií]vel\s+em',
    r'Exig[ií]bilidade\s+do',
    r'Departamento\s+de\s+Administra',
    r'NFS-e\s+Nacional\s*:',
    r'Incen\w*ivador\s+Cultural',
    r'ELETR[ÔO]NICA\s*-\s*NFS-e',
    r'FEIRANAC_',
)


def eh_template(texto: str) -> bool:
    """True para o template foto/NFS-e Nacional de Feira de Santana.

    Gate ESTRUTURAL (nao pela cidade sozinha, que e marca compartilhada com
    tomadores/filiais de outras notas): exige a cidade E ao menos 2 marcas do
    template, tolerantes a OCR."""
    if not re.search(r'FEIRA\s+DE\s+SANTANA', texto, re.IGNORECASE):
        return False
    marcas = sum(1 for p in _MARCAS_TEMPLATE if re.search(p, texto, re.IGNORECASE))
    return marcas >= 2


# --------------------------------------------------------------------------
# CNPJ / chave de acesso
# --------------------------------------------------------------------------

def cnpj_valido(doc: str) -> bool:
    d = re.sub(r'\D', '', doc)
    if len(d) != 14 or d == d[0] * 14:
        return False
    for i in (12, 13):
        pesos = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2] if i == 12 else [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
        resto = sum(int(d[n]) * pesos[n] for n in range(i)) % 11
        dv = 0 if 11 - resto >= 10 else 11 - resto
        if dv != int(d[i]):
            return False
    return True


def completar_cnpj_por_sufixo(sufixo: str) -> List[str]:
    """Todas as completacoes de 14 digitos, validas por checksum, de um sufixo
    confiavel (os digitos iniciais ficaram fora do enquadramento da foto)."""
    sufixo = re.sub(r'\D', '', sufixo)
    faltam = 14 - len(sufixo)
    if faltam < 0 or faltam > 4:
        return []
    if faltam == 0:
        return [sufixo] if cnpj_valido(sufixo) else []
    return [
        ''.join(pref) + sufixo
        for pref in itertools.product('0123456789', repeat=faltam)
        if cnpj_valido(''.join(pref) + sufixo)
    ]


def resolver_cnpj_por_sufixo(sufixo: str, razao_ocr: str = '') -> Tuple[Optional[str], Optional[str]]:
    """(cnpj, origem) a partir do sufixo lido.

    - exatamente UMA completacao valida -> aceita ('checksum_unico');
    - varias -> so aceita se EXATAMENTE UMA delas for contraparte confirmada
      pelo usuario E o nome lido casar o fim do nome dela ('contraparte_confirmada');
    - caso contrario (None, None): o chamador usa sentinela + aviso."""
    completacoes = completar_cnpj_por_sufixo(sufixo)
    if len(completacoes) == 1:
        return completacoes[0], 'checksum_unico'
    confirmadas = [
        c for c in completacoes
        if c in CONTRAPARTES_CONFIRMADAS
        and re.search(CONTRAPARTES_CONFIRMADAS[c][1], razao_ocr or '', re.IGNORECASE)
    ]
    if len(confirmadas) == 1:
        return confirmadas[0], 'contraparte_confirmada'
    return None, None


def corrigir_razao_confirmada(cnpj: str, razao_ocr: str) -> str:
    """Razao correta de contraparte confirmada, gated pelo CNPJ ja resolvido
    (familia 19: nunca heuristica generica de caracteres)."""
    if cnpj in CONTRAPARTES_CONFIRMADAS and re.search(
            CONTRAPARTES_CONFIRMADAS[cnpj][1], razao_ocr or '', re.IGNORECASE):
        return CONTRAPARTES_CONFIRMADAS[cnpj][0]
    return razao_ocr


def decodificar_chave(chave: str, emissao_aamm: Optional[str] = None) -> Optional[Dict[str, str]]:
    """Decodifica e VALIDA a chave NFS-e Nacional de 50 digitos.

    cMun(7) | amb(1) | tpInsc(1) | CNPJ(14) | nNFSe(13) | AAMM(4) | cod+DV(10).
    Valida: cMun de Feira de Santana, CNPJ com checksum, mes valido e, quando
    conhecido, AAMM igual ao mes/ano da emissao impressa."""
    chave = re.sub(r'\D', '', chave or '')
    if len(chave) != 50 or chave[:7] != COD_IBGE_FEIRA:
        return None
    cnpj, numero, aamm = chave[9:23], chave[23:36], chave[36:40]
    if not cnpj_valido(cnpj):
        return None
    if not 1 <= int(aamm[2:]) <= 12:
        return None
    if emissao_aamm and aamm != emissao_aamm:
        return None
    return {'chave': chave, 'cnpj': cnpj, 'numero': numero, 'aamm': aamm}


def extrair_chaves_de_texto(texto: str) -> List[str]:
    """Corridas de 50 digitos (tolerando espacos soltos do OCR) no texto."""
    chaves: List[str] = []
    for m in re.finditer(r'\d(?:[ \t]?\d){49,}', texto or ''):
        digitos = re.sub(r'\D', '', m.group(0))
        if len(digitos) == 50:
            chaves.append(digitos)
    return chaves


def votar_chave(leituras: Sequence[str], emissao_aamm: Optional[str] = None) -> Optional[str]:
    """Chave vencedora entre leituras independentes: so conta leitura que passa
    na validacao estrutural, e o vencedor precisa de >= 2 votos e de mais votos
    que o segundo colocado (empate -> None = sentinela)."""
    validas = [c for c in leituras if decodificar_chave(c, emissao_aamm)]
    if not validas:
        return None
    ranking = Counter(validas).most_common()
    if ranking[0][1] < 2:
        return None
    if len(ranking) > 1 and ranking[1][1] == ranking[0][1]:
        return None
    return ranking[0][0]


def aamm_da_emissao(texto: str) -> Optional[str]:
    """AAMM da primeira data+hora "dd/mm/aaaa hh:mm" da nota."""
    m = re.search(r'(\d{2})/(\d{2})/(\d{4})\s+\d{2}:\d{2}', texto or '')
    return (m.group(3)[2:] + m.group(2)) if m else None


# --------------------------------------------------------------------------
# Marcadores sinteticos e campos do corpo
# --------------------------------------------------------------------------

def ler_marcadores(texto: str) -> Dict[str, List[str]]:
    """Linhas `FEIRANAC_<CHAVE>: <valor>` -> {CHAVE: [valores]}."""
    saida: Dict[str, List[str]] = {}
    for m in re.finditer(r'^FEIRANAC_([A-Z_]+):[ \t]*(.*)$', texto or '', re.MULTILINE):
        saida.setdefault(m.group(1), []).append(m.group(2).strip())
    return saida


def sem_acento(s: str) -> str:
    return ''.join(c for c in unicodedata.normalize('NFD', s) if unicodedata.category(c) != 'Mn')


_ROTULOS_RAZAO = re.compile(
    r'^(?:Nome\s*Fantasia|CNPJ|CPF|Inscri|Email|E-mail|Fone|Endere|\W*$)', re.IGNORECASE)


def extrair_razoes(texto: str) -> List[str]:
    """Razao social (1a linha util apos cada rotulo "Razao Social"), na ordem
    do documento: [0] prestador, [1] tomador. Corta no fim da LINHA: o rotulo
    da linha seguinte ("Nome Fantasia / Email") nao entra no nome."""
    razoes: List[str] = []
    linhas = (texto or '').split('\n')
    for i, linha in enumerate(linhas):
        if not re.search(r'Raz[ãa]o\s+Social', linha, re.IGNORECASE):
            continue
        for prox in linhas[i + 1:i + 4]:
            prox = prox.strip()
            if not prox or _ROTULOS_RAZAO.match(prox):
                continue
            razoes.append(re.sub(r'\s+', ' ', prox).strip(' .,;|'))
            break
    return razoes


def parse_endereco_prefixo(prefixo: str) -> Dict[str, Optional[str]]:
    """"<logradouro>, <numero>[, <complemento>][, | - ]<bairro>" -> campos."""
    prefixo = re.sub(r'\s+', ' ', (prefixo or '').replace('|', ' ')).strip(' -,.;:')
    m = re.match(r'^(?P<log>.+?),\s*(?P<num>\d+[A-Za-z]?|S/?N)\b(?P<resto>.*)$', prefixo, re.IGNORECASE)
    if not m:
        return {'logradouro': prefixo or None, 'numero': None, 'complemento': None, 'bairro': None}
    resto = m.group('resto').strip(' ,-')
    partes = [p.strip() for p in re.split(r'\s*,\s*|\s+-\s+', resto) if p.strip()]
    bairro = partes[-1] if partes else None
    complemento = ', '.join(partes[:-1]) if len(partes) > 1 else None
    numero = m.group('num').upper()
    return {
        'logradouro': m.group('log').strip(' .'),
        'numero': 'S/N' if re.fullmatch(r'S/?N', numero) else numero,
        'complemento': complemento,
        'bairro': bairro,
    }


def logradouro_sem_fragmento_cortado(logradouro: str) -> Tuple[str, bool]:
    """(logradouro, cortado). A borda esquerda da foto corta o tipo de via
    ("RUA"/"AVENIDA" viram "UA"/"ida"). Sem tipo de via reconhecivel, um 1o
    token de <= 4 letras e resto de palavra cortada: descartado (nao se
    completa o que a foto nao mostra). `cortado` sinaliza o aviso."""
    texto = (logradouro or '').strip()
    if not texto:
        return texto, False
    primeiro, _, resto = texto.partition(' ')
    if sem_acento(primeiro).upper().strip('.') in {sem_acento(t).upper() for t in _TIPOS_VIA}:
        return texto, False
    if resto and len(primeiro) <= 4 and (primeiro.isalpha() or len(primeiro) == 1):
        return resto.strip(), True
    return texto, True


def descricao_sem_inicio_cortado(linhas: Sequence[str]) -> List[str]:
    """Remove o 1o token de cada linha de descricao (palavra cortada pela borda)."""
    saida = []
    for linha in linhas:
        _, _, resto = linha.strip().partition(' ')
        saida.append(resto.strip() if resto else linha.strip())
    return saida


def cabecalho_emissao(texto: str) -> Optional[Dict[str, object]]:
    """Linha de valores do cabecalho "Emissao | Periodo de Competencia |
    Municipio de Prestacao do Servico": "14/12/2026 08:39:20 12/2026
    Lajedinho - BA". A data+hora SEGUIDA da competencia MM/AAAA (o
    "Visualizado em: ..." do rodape e o "Vencimento" da descricao nao tem
    competencia ao lado). None se a linha nao foi lida inteira."""
    from datetime import datetime
    m = re.search(r'^\W{0,3}(\d{2})/(\d{2})/(\d{4})\s+(\d{2}):(\d{2}):(\d{2})\s+(\d{2})/(\d{4})\b[ \t]*(.*)$',
                  texto or '', re.MULTILINE)
    if not m:
        return None
    dia, mes, ano, hh, mi, ss, mes_c, ano_c, resto = m.groups()
    try:
        emissao = datetime(int(ano), int(mes), int(dia), int(hh), int(mi), int(ss))
        competencia = datetime(int(ano_c), int(mes_c), 1)
    except ValueError:
        return None
    mm = re.match(r'([A-Za-zÀ-ú][A-Za-zÀ-ú .\'-]*?)\s+-\s+([A-Z]{2})\b', resto.strip())
    municipio, uf = (mm.group(1).strip(), mm.group(2)) if mm and mm.group(2) in UFS_BRASIL else ('', '')
    return {'emissao': emissao, 'competencia': competencia, 'municipio': municipio, 'uf': uf}


def municipio_exigibilidade(texto: str, municipio_prestacao: str) -> bool:
    """"Exigibilidade do ISS: Exigivel em <municipio>" confirma o municipio de
    prestacao lido no cabecalho (mesmo nome, sem acento/caixa)."""
    if not municipio_prestacao:
        return False
    m = re.search(r'Exig[ií]vel\s+em\s+([^\n]+)', texto or '', re.IGNORECASE)
    if not m:
        return False
    alvo = sem_acento(municipio_prestacao).upper()
    lido = re.sub(r'\s+', ' ', sem_acento(m.group(1))).upper().strip()
    return lido == alvo or lido.startswith(alvo + ' ')


# Subitens da LC 116/2003 conferidos em notas reais deste template (texto
# oficial do subitem, como o template o imprime logo apos o codigo). Nao e a
# lista completa: serve so para conferir um codigo cuja borda foi cortada.
_SUBITENS_LC116 = {
    '0719': 'Acompanhamento e fiscalizacao da execucao de obras de engenharia, arquitetura e urbanismo',
}


def item_lc116_conferido(linhas: Sequence[str]) -> Optional[Tuple[str, bool]]:
    """(codigo, completado) do item da LC 116 na linha "<nnnn> - <descricao
    oficial do subitem>". So quando a descricao impressa e o texto oficial de
    um subitem conhecido E os 3 ultimos digitos lidos sao os dele: a borda
    esquerda do scan torto corta o 1o digito ("0719" lido "9719"/"2719" -
    INFRATECH nº 2026000001151). `completado` = o 1o digito lido divergia."""
    for linha in linhas:
        m = re.search(r'(\d{4})\s+-\s+(.+)$', linha or '')
        if not m:
            continue
        lido, desc = m.group(1), re.sub(r'\s+', ' ', sem_acento(m.group(2))).lower()
        for codigo, oficial in _SUBITENS_LC116.items():
            oficial_n = sem_acento(oficial).lower()
            prefixo = desc[:len(oficial_n)]
            if difflib.SequenceMatcher(None, prefixo, oficial_n).ratio() >= 0.95 and lido[-3:] == codigo[-3:]:
                return codigo, lido != codigo
    return None


_RE_RESIDUO_BORDA = re.compile(r'^[\'"`*“”‘’«»,.:;|!]+(?=[A-Za-zÀ-ú])')


def sem_residuo_de_borda(linha: str) -> Tuple[str, bool]:
    """(linha, cortada). O fiapo da 1a letra cortada pela borda esquerda do
    scan vira um sinal solto no OCR ("'restacao", "“axa", "*encimento"): o
    sinal sai, a letra cortada NAO e completada."""
    limpa = _RE_RESIDUO_BORDA.sub('', (linha or '').strip())
    return limpa, limpa != (linha or '').strip()


def parse_valor_br(s: str) -> float:
    return float(s.replace('.', '').replace(',', '.'))


_RE_MONEY = re.compile(r'^\d{1,3}(?:\.\d{3})*,\d{2}$')


# --------------------------------------------------------------------------
# Recortes OCR dedicados
# --------------------------------------------------------------------------

def _ocr_libs():
    import pymupdf
    import pytesseract
    from PIL import Image
    from ..utils.tesseract_config import configurar_pytesseract
    configurar_pytesseract(pytesseract)
    return pymupdf, pytesseract, Image


def _render(page, zoom: float, angle: int):
    pymupdf, _, Image = _ocr_libs()
    pix = page.get_pixmap(matrix=pymupdf.Matrix(zoom, zoom))
    img = Image.open(io.BytesIO(pix.tobytes('png')))
    if angle:
        img = img.rotate(-angle, expand=True)
    return img.convert('L')


# --------------------------------------------------------------------------
# Correcao do scan integro INCLINADO (achado real 2026-12-17, INFRATECH nº
# 2026000001150/1151 -> SINAL CONSTRUTORA): folha alimentada torta (+1,20 e
# +1,55 graus) e um risco vertical de sujeira do vidro do scanner atravessando
# a pagina inteira. Os recortes sao faixas horizontais: com a folha torta a
# ponta direita da linha (municipio/UF do endereco) sai da faixa, e o risco
# sobre o "3" de "1.381,62" faz o Tesseract ler "1.881,62" em toda leitura.
#
# A inclinacao e MEDIDA em cada pagina (perfil de projecao horizontal, ~0,1 s
# a 1x), nao tirada de uma tabela de angulos "comuns": no corpus as paginas
# escaneadas vao de -1,05 a +2,50 graus sem agrupamento por emissor/layout, e
# um angulo guardado errado entortaria uma pagina reta. Medido x OCR de
# pagina inteira (~25-35 s), tabela nao economizaria nada relevante.
# --------------------------------------------------------------------------

INCLINACAO_MINIMA = 0.3   # graus; abaixo disso a pagina segue como sempre
INCLINACAO_MAXIMA = 3.0


def estimar_inclinacao(img) -> float:
    """Angulo (graus, sentido anti-horario do PIL) que deixa as linhas de texto
    na horizontal: maximiza a variancia do perfil de projecao horizontal.
    Busca grossa (0,25) e refinamento (0,05) em +-3 graus."""
    import numpy as np
    from PIL import Image
    base = Image.fromarray((np.asarray(img.convert('L')) < 160).astype('uint8') * 255)

    def _score(a: float) -> float:
        rot = base.rotate(a, resample=Image.NEAREST, fillcolor=0)
        return float(np.asarray(rot, dtype='float32').sum(axis=1).var())

    passos = int(INCLINACAO_MAXIMA / 0.25)
    grosso = max((_score(i * 0.25), i * 0.25) for i in range(-passos, passos + 1))[1]
    fino = max((_score(grosso + j * 0.05), grosso + j * 0.05) for j in range(-5, 6))[1]
    return round(fino, 2)


def colunas_de_risco_vertical(img, fracao: float = 0.6) -> List[int]:
    """Colunas escuras em mais de `fracao` da altura da pagina inteira: risco
    vertical do scanner (nenhum fio impresso do template chega perto disso -
    as grades sao horizontais; o texto mais denso fica abaixo de 0,4)."""
    import numpy as np
    escuro = np.asarray(img.convert('L')) < 160
    return [int(c) for c in np.where(escuro.mean(axis=0) > fracao)[0]]


def sem_riscos_verticais(img, colunas: Sequence[int]):
    """Branqueia as colunas do risco (+-1 px de folga)."""
    if not colunas:
        return img
    import numpy as np
    from PIL import Image
    arr = np.asarray(img.convert('L')).copy()
    for c in colunas:
        arr[:, max(0, c - 1):c + 2] = 255
    return Image.fromarray(arr)


def eh_scan_integro(texto_base: str) -> bool:
    """O OCR de pagina inteira leu o cabecalho "DESCRICAO DOS SERVICOS" sem
    corte de borda: scan integro (nao a foto de celular cortada do template
    original). Mesmo criterio do marcador DESC_CORTADO 0, no texto base."""
    return bool(re.search(r'\bDESCRI[ÇC][ÃA]O\s+DOS\s+SERVI[ÇC]OS', texto_base or ''))


class _Pagina:
    """Pagina + orientacao ja corrigida, com cache de renders por zoom (o mesmo
    zoom e reaproveitado entre recortes - renderizar domina o custo).

    `inclinacao`/`riscos` (modo corrigido do scan integro inclinado): cada
    render tem o risco vertical branqueado e depois e desentortado. Com os
    dois zerados o render e o de sempre, byte a byte."""

    def __init__(self, page, angle: int, inclinacao: float = 0.0, riscos: bool = False) -> None:
        self.page = page
        self.angle = angle
        self.inclinacao = inclinacao
        self.riscos = riscos
        self._cache: Dict[float, object] = {}

    @property
    def corrigida(self) -> bool:
        return bool(self.inclinacao or self.riscos)

    def render(self, zoom: float):
        if zoom not in self._cache:
            img = _render(self.page, zoom, self.angle)
            if self.riscos:
                img = sem_riscos_verticais(img, colunas_de_risco_vertical(img))
            if self.inclinacao:
                _, _, Image = _ocr_libs()
                img = img.rotate(self.inclinacao, resample=Image.BICUBIC, fillcolor=255)
            self._cache[zoom] = img
        return self._cache[zoom]


def _palavras(img) -> List[dict]:
    _, pytesseract, _ = _ocr_libs()
    d = pytesseract.image_to_data(img, lang='por', output_type=pytesseract.Output.DICT)
    return [
        {'t': (d['text'][i] or '').strip(), 'l': d['left'][i], 'top': d['top'][i],
         'w': d['width'][i], 'h': d['height'][i]}
        for i in range(len(d['text'])) if (d['text'][i] or '').strip()
    ]


def _ler(img, psm: int) -> str:
    _, pytesseract, _ = _ocr_libs()
    return pytesseract.image_to_string(img, lang='por', config=f'--psm {psm}')


def _banda(pg: _Pagina, zoom: float, zoom_ref: float, x0: float, y0: float, x1: Optional[float], y1: float):
    """Recorte [x0..x1] x [y0..y1] (coordenadas do render de referencia
    `zoom_ref`) renderizado em `zoom`. x1 None = largura inteira."""
    img = pg.render(zoom)
    s = zoom / zoom_ref
    largura = img.size[0]
    return img.crop((
        int(max(0, x0) * s), int(max(0, y0) * s),
        int(x1 * s) if x1 is not None else largura, min(img.size[1], int(y1 * s))))


def _voto_distinto_zoom(candidatos: Sequence[Tuple[float, str]]) -> Optional[str]:
    """Valor com >= 2 votos de ZOOMS DISTINTOS e mais votos que o 2o colocado
    (familia 4: so e evidencia a concordancia entre leituras independentes)."""
    if not candidatos:
        return None
    zooms_por_valor: Dict[str, set] = {}
    contagem: Counter = Counter()
    for zoom, valor in candidatos:
        zooms_por_valor.setdefault(valor, set()).add(zoom)
        contagem[valor] += 1
    ranking = contagem.most_common()
    vencedor, votos = ranking[0]
    if len(zooms_por_valor[vencedor]) < 2:
        return None
    if len(ranking) > 1 and ranking[1][1] == votos:
        return None
    return vencedor


def _recorte_chave(pg, palavras, h_pagina, texto_base) -> List[str]:
    aamm = aamm_da_emissao(texto_base)
    ancoras = [p for p in palavras
               if p['top'] > 0.5 * h_pagina
               and (re.search(r'MA[ÇC][ÕO]ES$', p['t']) or p['t'] == 'IBPT' or p['t'].lower() == 'federal')]
    if not ancoras:
        return []
    y_ancora = min(a['top'] for a in ancoras)
    leituras = list(extrair_chaves_de_texto(texto_base))
    for zoom in (2.5, 3.0):
        for recuo in (0, 20, 60):
            img = _banda(pg, zoom, 3.0, 0, y_ancora - recuo, None, h_pagina)
            for psm in (6, 4):
                leituras.extend(extrair_chaves_de_texto(_ler(img, psm)))
    vencedora = votar_chave(leituras, aamm)
    return [f'FEIRANAC_CHAVE: {vencedora}'] if vencedora else []


def _sufixo_cnpj_da_linha(pg, palavras, token_cep, y_piso) -> Optional[str]:
    """Sufixo confiavel do CNPJ impresso logo acima da linha de endereco.

    O 1o digito visivel fica clipado na borda esquerda e o Tesseract o troca
    ("9"->"2"/"1"/"7"): so os digitos depois dele entram no sufixo."""
    rotulos = [p for p in palavras
               if re.match(r'Inscri', p['t'], re.IGNORECASE)
               and y_piso < p['top'] < token_cep['top'] - 0.5 * token_cep['h']]
    if not rotulos:
        return None
    ref = max(rotulos, key=lambda p: p['top'])
    y0 = ref['top'] + ref['h'] + 2
    y1 = token_cep['top'] - 2
    if y1 - y0 < 20:
        return None
    candidatos: List[Tuple[float, str]] = []
    for zoom in (3.0, 3.5, 4.0, 5.0):
        img = _banda(pg, zoom, 3.0, 0, y0, 0.4 * max(p['l'] + p['w'] for p in palavras), y1)
        for psm in (6,):
            m = re.search(r'([\d.,]{3,14})/(\d{4})-(\d{2})', _ler(img, psm))
            if not m:
                continue
            esq = re.sub(r'\D', '', m.group(1))
            if len(esq) < 8:
                esq = esq[1:]
            sufixo = esq + m.group(2) + m.group(3)
            if len(sufixo) >= 9:
                candidatos.append((zoom, sufixo))
    return _voto_distinto_zoom(candidatos)


def _municipio_uf_da_cauda(cauda: str, tolerante: bool = False) -> Optional[Tuple[str, str]]:
    """(municipio, UF) do fim da linha de endereco ("... - Pojuca - BA").

    Padrao: "- <municipio> - <UF>" no FIM da leitura. `tolerante` (modo
    corrigido do scan inclinado): o risco vertical do scanner a direita vira
    lixo depois da UF ("- Pojuca - BA | E]") - vale o ULTIMO "- <mun> - <UF>"
    com UF valida seguida de fronteira de palavra."""
    cauda = (cauda or '').strip()
    rx = r'-\s*([A-Za-zÀ-ú][A-Za-zÀ-ú ]{2,40}?)\s*-\s*([A-Z]{2})'
    if not tolerante:
        mm = re.search(rx + r'\s*$', cauda)
        return (mm.group(1).strip(), mm.group(2)) if mm and mm.group(2) in UFS_BRASIL else None
    achados = [m for m in re.finditer(rx + r'(?![A-Za-zÀ-ú])', cauda) if m.group(2) in UFS_BRASIL]
    return (achados[-1].group(1).strip(), achados[-1].group(2)) if achados else None


def _recorte_enderecos_e_cnpjs(pg, palavras) -> List[str]:
    saida: List[str] = []
    ancora_prest = [p for p in palavras if p['t'] == 'PRESTADOR']
    if not ancora_prest:
        return saida
    y_prest = min(p['top'] for p in ancora_prest)
    ceps = sorted((p for p in palavras if re.fullmatch(r'CEP[:;.]?', p['t']) and p['top'] > y_prest),
                  key=lambda p: p['top'])
    for rotulo, token in zip(('PREST', 'TOM'), ceps[:2]):
        leituras: List[Tuple[str, str, str]] = []
        for zoom in (3.0, 3.5, 4.0, 5.0):
            h = token['h']
            img = _banda(pg, zoom, 3.0, 0, token['top'] - 0.7 * h, None, token['top'] + 1.9 * h)
            txt = _ler(img, 7).strip().replace('\n', ' ')
            m = re.match(r'^(.*?)\s*[-–]?\s*CEP\s*[:;.]?\s*(\d{5})\s*-?\s*(\d{3})(.*)$', txt)
            if m:
                leituras.append((m.group(1), m.group(2) + m.group(3), m.group(4)))
        ceps_lidos = Counter(c for _, c, _ in leituras)
        if not ceps_lidos or ceps_lidos.most_common(1)[0][1] < 2:
            continue
        cep = ceps_lidos.most_common(1)[0][0]
        prefixos = [p for p, c, _ in leituras if c == cep]
        # medoide: o prefixo mais parecido com os demais (um unico erro de
        # leitura nao decide, e nenhum texto e inventado - sempre uma leitura real)
        prefixo = max(prefixos, key=lambda a: sum(
            difflib.SequenceMatcher(None, sem_acento(a).upper(), sem_acento(b).upper()).ratio()
            for b in prefixos))
        caudas: Counter = Counter()
        for _, c, cauda in leituras:
            mm = _municipio_uf_da_cauda(cauda, tolerante=pg.corrigida)
            if c == cep and mm:
                caudas[f'{mm[0]}|{mm[1]}'] += 1
        municipio, uf = '', ''
        if caudas and caudas.most_common(1)[0][1] >= 2:
            municipio, uf = caudas.most_common(1)[0][0].split('|')
        prefixo_limpo = prefixo.replace('|', ' ').strip()
        saida.append(f'FEIRANAC_END_{rotulo}: {prefixo_limpo}|{cep}|{municipio}|{uf}')
        sufixo = _sufixo_cnpj_da_linha(pg, palavras, token, y_prest)
        if sufixo:
            saida.append(f'FEIRANAC_CNPJ_{rotulo}_SUFIXO: {sufixo}')
    return saida


# Subclasses CNAE 2.3 do grupo 69 (atividades juridicas): so servem para
# descartar leitura IMPOSSIVEL (ex.: "6911704" nao existe) - nao e tabela
# completa de CNAE.
_CNAE_GRUPO_69 = frozenset({'6911701', '6911702', '6911703', '6912500'})


def cnae_plausivel(cnae: str) -> bool:
    return cnae in _CNAE_GRUPO_69 if cnae[:2] == '69' else True


def _recorte_cnae(pg, palavras) -> List[str]:
    ancoras = [p for p in palavras if re.fullmatch(r'CNAE:?', p['t'])]
    if not ancoras:
        return []
    a = ancoras[0]
    candidatos: List[Tuple[float, str]] = []
    for zoom in (3.0, 3.25, 3.5, 3.75, 4.0, 4.5, 5.0):
        img = _banda(pg, zoom, 3.0, a['l'], a['top'] - 0.6 * a['h'],
                     a['l'] + 6 * a['w'], a['top'] + 1.7 * a['h'])
        m = re.search(r'CNAE\W*(\d{7})\b', _ler(img, 7))
        if m and cnae_plausivel(m.group(1)):
            candidatos.append((zoom, m.group(1)))
    cnae = _voto_distinto_zoom(candidatos)
    return [f'FEIRANAC_CNAE: {cnae}'] if cnae else []


def _recorte_valores(pg, palavras) -> List[str]:
    liq = [p for p in palavras if re.fullmatch(r'L[ií]quido', p['t'], re.IGNORECASE)]
    if not liq:
        return []
    ref = max(liq, key=lambda p: p['top'])
    _, pytesseract, _ = _ocr_libs()
    votos: Dict[str, List[Tuple[float, str]]] = {'SERVICOS': [], 'LIQUIDO': [], 'ISS': []}
    for zoom in (3.0, 3.5, 4.0):
        s = zoom / 3.0
        img = _banda(pg, zoom, 3.0, 0, ref['top'] - 5, None, ref['top'] + 4.5 * ref['h'])
        d = pytesseract.image_to_data(img, lang='por', config='--psm 6', output_type=pytesseract.Output.DICT)
        toks = [{'t': (d['text'][i] or '').strip(), 'cx': (d['left'][i] + d['width'][i] / 2) / s,
                 'l': d['left'][i] / s, 'top': d['top'][i] / s, 'h': d['height'][i] / s}
                for i in range(len(d['text'])) if (d['text'][i] or '').strip()]
        liq_b = [t for t in toks if re.fullmatch(r'L[ií]quido', t['t'], re.IGNORECASE)]
        if not liq_b:
            continue
        lb = liq_b[0]
        mesma_linha = [t for t in toks if abs(t['top'] - lb['top']) <= 15]
        colunas = {'LIQUIDO': lb['cx']}
        serv = [t for t in mesma_linha if re.fullmatch(r'Servi[çc]os', t['t'], re.IGNORECASE)]
        if serv:
            colunas['SERVICOS'] = serv[0]['cx']
        iss = sorted((t for t in mesma_linha if t['t'] == 'ISS'), key=lambda t: t['l'])
        if iss:
            colunas['ISS'] = iss[0]['cx'] + 25
        dinheiro = [t for t in toks if _RE_MONEY.match(t['t']) and t['top'] > lb['top'] + 0.9 * lb['h']]
        for nome, cx in colunas.items():
            proximos = [(abs(t['cx'] - cx), t['t']) for t in dinheiro if abs(t['cx'] - cx) <= 90]
            if proximos:
                votos[nome].append((zoom, min(proximos)[1]))
    saida = []
    for nome, v in votos.items():
        lido = _voto_distinto_zoom(v)
        if lido:
            saida.append(f'FEIRANAC_VALOR_{nome}: {lido}')
    return saida


def _recorte_descricao(pg, palavras) -> List[str]:
    prest = [p for p in palavras if p['t'] == 'PRESTADO']
    fim = [p for p in palavras if re.fullmatch(r'F?EDERAIS', p['t'])]
    if not prest or not fim:
        return []
    y0 = prest[0]['top'] - 3
    y1 = min(f['top'] for f in fim if f['top'] > y0) - 3 if any(f['top'] > y0 for f in fim) else None
    if y1 is None:
        return []
    texto = _ler(_banda(pg, 3.0, 3.0, 0, y0, None, y1), 6)
    linhas = [re.sub(r'\s+', ' ', ln).strip() for ln in texto.split('\n')]
    saida: List[str] = []
    em_descricao = False
    cortado = True
    for ln in linhas:
        letras = len(re.findall(r'[A-Za-zÀ-ú]', ln))
        if re.search(r'[ÇC][ÃA]O\s+DOS\s+SERVI', ln, re.IGNORECASE) and letras < 30:
            em_descricao = True
            cortado = not re.search(r'DESCRI[ÇC][ÃA]O', ln, re.IGNORECASE)
            continue
        if re.search(r'PRESTADO\b', ln) and letras < 15:
            continue
        if letras < 12 or letras < 0.5 * len(ln.replace(' ', '')):
            continue
        saida.append(f"FEIRANAC_{'DESC' if em_descricao else 'SERVICO'}: {ln}")
    if em_descricao:
        saida.append(f'FEIRANAC_DESC_CORTADO: {1 if cortado else 0}')
    return saida


# --------------------------------------------------------------------------
# Variante ESCANEADA sem corte de borda (achado real 2026-12-10: NFS-e nº
# 2026000001349, GM PECAS E SERVICOS LTDA -> SINAL CONSTRUTORA LTDA). O scan
# e integro (o cabecalho "DESCRICAO DOS SERVICOS" sai inteiro -> DESC_CORTADO
# 0), entao as grades TRIBUTOS FEDERAIS / VALORES sao legiveis e lidas aqui,
# e a descricao vem de um recorte que descarta o carimbo manuscrito
# (CC/CF/RATEIO/VISTO) ao lado do texto.
# --------------------------------------------------------------------------

_ROTULOS_GRADE = {
    'FED': re.compile(r'\bINSS\b.*\bIR\b', re.IGNORECASE),
    # "alor": a borda esquerda do scan torto corta o "V" (INFRATECH nº 1151).
    'VAL': re.compile(r'alor\s+dos\s+Servi', re.IGNORECASE),
    'IBS': re.compile(r'Valor\s+Total', re.IGNORECASE),
}


def scan_sem_corte(marcadores: Dict[str, List[str]]) -> bool:
    """True quando o recorte da descricao leu o cabecalho "DESCRICAO DOS
    SERVICOS" inteiro (borda esquerda nao cortada): scan integro, nao a foto
    de celular cortada do template original (DESC_CORTADO 1)."""
    return (marcadores.get('DESC_CORTADO') or [''])[0] == '0'


def linhas_de_grade(texto: str) -> Dict[str, str]:
    """{FED|VAL|IBS: linha de valores} - a 1a linha nao vazia apos o rotulo
    de cada grade, quando traz ao menos 2 valores monetarios."""
    saida: Dict[str, str] = {}
    linhas = [ln.strip() for ln in (texto or '').split('\n')]
    for i, linha in enumerate(linhas):
        if linha.startswith('FEIRANAC_'):
            continue
        for chave, rotulo in _ROTULOS_GRADE.items():
            if chave in saida or not rotulo.search(linha):
                continue
            prox = next((ln for ln in linhas[i + 1:i + 4] if ln), '')
            if sum(1 for tok in prox.split() if _RE_MONEY.match(tok)) >= 2:
                saida[chave] = prox
    return saida


def _campos_da_grade(chave: str, linha: str) -> Dict[str, str]:
    """Campos por POSICAO ancorada nos extremos da linha (uma celula do meio
    mal lida - ex.: "PIS Proprio" lido "Aa Ro)" - nao desloca as demais)."""
    toks = linha.split()

    def _m(i: int) -> Optional[str]:
        try:
            return toks[i] if _RE_MONEY.match(toks[i]) else None
        except IndexError:
            return None

    if chave == 'FED' and len(toks) >= 4:
        campos = {'inss': _m(0), 'ir': _m(1), 'pcc': _m(-2), 'outras': _m(-1)}
    elif chave == 'VAL' and len(toks) >= 7 and all(_m(i) for i in range(7)):
        campos = {'servicos': toks[0], 'deducoes': toks[1], 'desc_cond': toks[2],
                  'desc_incond': toks[3], 'bc': toks[4], 'aliquota': toks[5], 'iss': toks[6]}
    elif chave == 'VAL' and len(toks) >= 7 and all(_m(i) for i in range(6)):
        # "ISS (R$)" impresso "*****" (lixo no OCR, 1+ tokens) e o valor, se
        # houver, na ULTIMA celula "ISS Retido (R$)" (achado real 2026-12-17,
        # INFRATECH nº 2026000001151: "1.490,00 0,00 0,00 0,00 1.490,00 5,00
        # asas ago 74,50"). Ancorado nos extremos como a grade FED.
        campos = {'servicos': toks[0], 'deducoes': toks[1], 'desc_cond': toks[2],
                  'desc_incond': toks[3], 'bc': toks[4], 'aliquota': toks[5],
                  'iss_retido': _m(-1) if len(toks) >= 8 else None}
    elif chave == 'IBS' and len(toks) >= 2:
        campos = {'liquido': _m(-2)}
    else:
        campos = {}
    return {k: v for k, v in campos.items() if v}


_RE_DESC_VALORES = {
    'ir': re.compile(r'Reten[çc][ãa]o\s+IRRF\b[^:\n]*:\s*R\$\s*(\d{1,3}(?:\.\d{3})*,\d{2})\b', re.IGNORECASE),
    'pcc': re.compile(r'Reten[çc][ãa]o\s+PIS\s*/\s*COFINS\s*/\s*CSLL\b[^:\n]*:\s*R\$\s*(\d{1,3}(?:\.\d{3})*,\d{2})\b',
                      re.IGNORECASE),
    'liquido': re.compile(r'Valor\s+L[ií]quido\s*:?\s*R\$\s*(\d{1,3}(?:\.\d{3})*,\d{2})\b', re.IGNORECASE),
}


def _vencedor(fontes_por_valor: Dict[str, set]) -> Optional[str]:
    """Valor lido por >= 2 fontes independentes e com mais fontes que o 2o."""
    if not fontes_por_valor:
        return None
    ranking = sorted(fontes_por_valor.items(), key=lambda kv: -len(kv[1]))
    if len(ranking[0][1]) < 2 or (len(ranking) > 1 and len(ranking[1][1]) == len(ranking[0][1])):
        return None
    return ranking[0][0]


_CAMPOS_IDENTIDADE = ('servicos', 'liquido', 'inss', 'ir', 'pcc', 'outras', 'desc_cond', 'desc_incond')


def resolver_valores_grade(fontes: Sequence[Tuple[str, Dict[str, str]]],
                           descricao: Sequence[str] = (),
                           celulas_iss_retido: Sequence[Tuple[str, str]] = ()
                           ) -> Tuple[Optional[Dict[str, object]], List[str]]:
    """Valores das grades TRIBUTOS FEDERAIS / VALORES por votacao + conferencia.

    `fontes`: [(nome da leitura, {FED|VAL|IBS: linha})] - pagina inteira e
    recortes em zooms distintos. `descricao`: linhas da discriminacao (o
    prestador repete ali "Retencao IRRF ...: R$ x", "Valor Liquido R$ y" -
    leitura independente das mesmas celulas).

    Retencoes/Servicos/Liquido: dentre os valores LIDOS (nada e derivado), a
    unica combinacao que fecha Servicos - INSS - IR - PIS/COFINS/CSLL -
    Outras - Descontos - [ISS, se retido] = Liquido; cada valor escolhido
    precisa de >= 2 leituras. O ISS Retido impresso "*****" e decidido pela
    mesma identidade (ISS deduzido do liquido ou nao). B.C./Aliquota/ISS:
    votados e aceitos so se B.C. x Aliquota = ISS e Aliquota <= 5% (LC 116,
    art. 8o). Sem combinacao unica -> (None, avisos): o chamador mantem o
    caminho antigo (sentinela + aviso).

    ISS (R$) impresso "*****" com o valor na celula "ISS Retido (R$)"
    (`celulas_iss_retido`: [(nome da leitura, valor)] do recorte dedicado,
    somadas as leituras da linha VALORES): vale a UNICA leitura (>= 2 fontes)
    igual a B.C. x Aliquota, e o ISS e retido - o Liquido ainda precisa fechar
    com ele deduzido."""
    votos: Dict[str, Dict[str, set]] = {}
    for nome, linhas in fontes:
        for chave, linha in (linhas or {}).items():
            for campo, valor in _campos_da_grade(chave, linha).items():
                votos.setdefault(campo, {}).setdefault(valor, set()).add(nome)
    for nome, valor in celulas_iss_retido:
        if _RE_MONEY.match(valor or ''):
            votos.setdefault('iss_retido', {}).setdefault(valor, set()).add(nome)
    texto_desc = '\n'.join(descricao)
    for campo, rx in _RE_DESC_VALORES.items():
        m = rx.search(texto_desc)
        if m:
            votos.setdefault(campo, {}).setdefault(m.group(1), set()).add('descricao')

    avisos: List[str] = []
    bc, aliq, iss = (_vencedor(votos.get(c, {})) for c in ('bc', 'aliquota', 'iss'))
    iss_retido_impresso = False
    if not iss and votos.get('iss_retido') and bc and aliq and parse_valor_br(aliq) <= 5.0:
        esperado = round(parse_valor_br(bc) * parse_valor_br(aliq) / 100.0, 2)
        conferidos = [v for v, f in votos['iss_retido'].items()
                      if len(f) >= 2 and abs(parse_valor_br(v) - esperado) < 0.011]
        if len(conferidos) == 1:
            iss, iss_retido_impresso = conferidos[0], True
    iss_ok = bool(bc and aliq and iss) and parse_valor_br(aliq) <= 5.0 and abs(
        round(parse_valor_br(bc) * parse_valor_br(aliq) / 100.0, 2) - parse_valor_br(iss)) < 0.011
    if not iss_ok:
        bc = aliq = iss = None
        avisos.append("B.C./Alíquota/Valor do ISS sem leitura confirmada (votação + conferência "
                      "B.C. × Alíquota = ISS) - mantidos zerados; confira no original")

    if any(not votos.get(c) for c in ('servicos', 'liquido')):
        return None, avisos
    candidatos = [sorted(votos.get(c, {'0,00': set()})) for c in _CAMPOS_IDENTIDADE]
    fechadas = []
    for combo in itertools.product(*candidatos):
        v = dict(zip(_CAMPOS_IDENTIDADE, (parse_valor_br(x) for x in combo)))
        retencoes = v['inss'] + v['ir'] + v['pcc'] + v['outras'] + v['desc_cond'] + v['desc_incond']
        for retido in ((True,) if iss_retido_impresso else (False, True) if iss else (False,)):
            esperado = v['servicos'] - retencoes - (parse_valor_br(iss) if retido else 0.0)
            if abs(esperado - v['liquido']) < 0.005:
                fechadas.append((combo, retido))
    if len(fechadas) != 1:
        return None, avisos
    combo, retido = fechadas[0]
    for campo, valor in zip(_CAMPOS_IDENTIDADE, combo):
        if campo in votos and len(votos[campo].get(valor, ())) < 2:
            return None, avisos
    saida: Dict[str, object] = {c: parse_valor_br(x) for c, x in zip(_CAMPOS_IDENTIDADE, combo)}
    deducoes = _vencedor(votos.get('deducoes', {}))
    saida['deducoes'] = parse_valor_br(deducoes) if deducoes else 0.0
    saida['bc'] = parse_valor_br(bc) if bc else 0.0
    saida['aliquota'] = parse_valor_br(aliq) / 100.0 if aliq else 0.0
    saida['iss'] = parse_valor_br(iss) if iss else 0.0
    saida['iss_retido'] = retido
    return saida, avisos


def _linhas_esquerdas(img, zoom: float, y0: float, gap: float = 260.0) -> List[Tuple[float, str]]:
    """(y, texto) de cada linha, so o trecho a ESQUERDA do 1o vao horizontal
    largo (o carimbo CC/CF/RATEIO fica a direita do texto da descricao).
    Coordenadas no render de referencia (zoom 3.0)."""
    _, pytesseract, _ = _ocr_libs()
    d = pytesseract.image_to_data(img, lang='por', config='--psm 6', output_type=pytesseract.Output.DICT)
    s = zoom / 3.0
    linhas: Dict[Tuple[int, int, int], List[Tuple[float, float, str]]] = {}
    for i, t in enumerate(d['text']):
        if (t or '').strip():
            chave = (d['block_num'][i], d['par_num'][i], d['line_num'][i])
            linhas.setdefault(chave, []).append((d['left'][i] / s, d['top'][i] / s + y0, t.strip()))
    saida = []
    for palavras in linhas.values():
        trecho = [palavras[0]]
        for p in palavras[1:]:
            if p[0] - trecho[-1][0] > gap:
                break
            trecho.append(p)
        if trecho[0][0] < 200:
            saida.append((trecho[0][1], ' '.join(t for _, _, t in trecho)))
    return saida


def _rotulo_tributos(token: str, tolerante: bool = False) -> bool:
    """Rotulo "TRIBUTOS" (FEDERAIS). `tolerante` (modo corrigido): a borda
    esquerda do scan torto corta/borra o "T" ("FRIBUTOS", "RIBUTOS")."""
    if token == 'TRIBUTOS':
        return True
    return tolerante and bool(re.fullmatch(r'[A-Z]?RIBUTOS', token))


def _recorte_descricao_scan(pg, palavras) -> List[str]:
    """Descricao do scan integro: linhas votadas entre zooms (>= 2 zooms
    distintos), cortando o carimbo manuscrito a direita. Linha sem consenso
    (residuo do carimbo/bordas da tabela) fica de fora; linha aceita com
    leituras divergentes vira marcador DESCSCAN_DIVERGENTE (aviso no extrator)."""
    cab = [p for p in palavras if re.match(r'DESCRI', p['t'])]
    fim = [p for p in palavras if _rotulo_tributos(p['t'], pg.corrigida)]
    if not cab or not fim:
        return []
    y0 = cab[0]['top'] + cab[0]['h'] + 2
    y1 = min((f['top'] for f in fim if f['top'] > y0), default=None)
    if y1 is None:
        return []
    largura = max(p['l'] + p['w'] for p in palavras)
    leituras: List[Tuple[float, float, str]] = []
    for zoom in (3.0, 3.5, 4.0, 4.5, 5.0):
        for x1 in (None, 0.5 * largura):
            for y, txt in _linhas_esquerdas(_banda(pg, zoom, 3.0, 0, y0, x1, y1), zoom, y0):
                txt = re.sub(r'\s+', ' ', txt).strip()
                if any(len(re.sub(r'\W', '', tok)) >= 4 for tok in txt.split()):
                    leituras.append((y, zoom, txt))
    leituras.sort()
    grupos: List[List[Tuple[float, float, str]]] = []
    for leitura in leituras:
        if grupos and leitura[0] - grupos[-1][0][0] <= 12:
            grupos[-1].append(leitura)
        else:
            grupos.append([leitura])
    saida: List[str] = []
    for grupo in grupos:
        zooms: Dict[str, set] = {}
        for _, zoom, txt in grupo:
            zooms.setdefault(txt, set()).add(zoom)
        vencedor = _vencedor(zooms)
        if not vencedor:
            continue
        saida.append(f'FEIRANAC_DESCSCAN: {vencedor}')
        outras = sorted(t for t in zooms if t != vencedor)
        if outras:
            saida.append(f"FEIRANAC_DESCSCAN_DIVERGENTE: {vencedor}|{' / '.join(outras)}")
    return saida


def _recorte_grades(pg, palavras) -> List[str]:
    """Linhas de valores das grades TRIBUTOS FEDERAIS / VALORES em 3 zooms
    (`FEIRANAC_GRADE_<FED|VAL|IBS>: <zoom>|<linha>`), votadas no extrator."""
    trib = [p for p in palavras if _rotulo_tributos(p['t'], pg.corrigida)]
    if not trib:
        return []
    y0 = trib[0]['top'] - 5
    outras = [p['top'] for p in palavras if p['t'] == 'OUTRAS' and p['top'] > y0]
    y1 = min(outras) if outras else y0 + 450
    saida: List[str] = []
    for zoom in (3.0, 3.5, 4.0):
        for chave, linha in linhas_de_grade(_ler(_banda(pg, zoom, 3.0, 0, y0, None, y1), 6)).items():
            saida.append(f'FEIRANAC_GRADE_{chave}: {zoom}|{linha}')
    return saida


def _recorte_iss_retido(pg, palavras) -> List[str]:
    """Celula "ISS Retido (R$)" da grade VALORES, relida sozinha em 5 zooms
    (`FEIRANAC_ISS_RETIDO: <zoom>|<valor>`). Na leitura da linha inteira o
    "*****" da celula vizinha "ISS (R$)" contamina a leitura (achado real,
    INFRATECH nº 2026000001150: "dic si TUAS" no lugar de "***** 77,75");
    isolada, binarizada e com margem branca, a celula sai limpa; o modelo
    `por` troca "77,75" por "77,15" em 4 de 5 zooms, o `eng` com whitelist de
    digitos le "77,75" nos 5 (medido nas duas notas, com e sem a correcao de
    inclinacao). Votada e conferida no extrator."""
    _, pytesseract, _ = _ocr_libs()
    from PIL import ImageOps
    rotulos = []
    for i, p in enumerate(palavras):
        if p['t'] != 'Retido' or i == 0:
            continue
        ant = palavras[i - 1]
        if re.fullmatch(r'I?[S$5]{2}', ant['t']) and abs(ant['top'] - p['top']) <= 15:
            rotulos.append(p)
    if not rotulos:
        return []
    r = max(rotulos, key=lambda p: p['top'])
    saida: List[str] = []
    for zoom in (3.0, 3.5, 4.0, 4.5, 5.0):
        img = _banda(pg, zoom, 3.0, r['l'] - 0.3 * r['w'], r['top'] + 1.3 * r['h'],
                     r['l'] + 2.4 * r['w'], r['top'] + 4.2 * r['h'])
        img = ImageOps.expand(img.point(lambda v: 255 if v > 170 else 0), 20, fill=255)
        lido = pytesseract.image_to_string(
            img, lang='eng', config='--psm 7 -c tessedit_char_whitelist=0123456789,.').strip()
        if _RE_MONEY.match(lido):
            saida.append(f'FEIRANAC_ISS_RETIDO: {zoom}|{lido}')
    return saida


_RE_FONE = re.compile(r'\(\d{2}\)\s*\d{4,5}-\d{4}')


def _recorte_contatos(pg, palavras) -> List[str]:
    """Fone/Fax do prestador e do tomador (celula abaixo de cada rotulo
    "Fone/Fax"), votado entre zooms distintos (`FEIRANAC_FONE_<PREST|TOM>`)."""
    ancora_prest = [p for p in palavras if p['t'] == 'PRESTADOR']
    ancora_tom = [p for p in palavras if p['t'] == 'TOMADOR']
    if not ancora_prest or not ancora_tom:
        return []
    y_prest = min(p['top'] for p in ancora_prest)
    y_tom = min(p['top'] for p in ancora_tom if p['top'] > y_prest) if any(
        p['top'] > y_prest for p in ancora_tom) else None
    if y_tom is None:
        return []
    rotulos = sorted((p for p in palavras if re.fullmatch(r'Fone/?Fax', p['t']) and p['top'] > y_prest),
                     key=lambda p: p['top'])
    saida: List[str] = []
    for papel, y0, y1 in (('PREST', y_prest, y_tom), ('TOM', y_tom, None)):
        no_bloco = [p for p in rotulos if p['top'] > y0 and (y1 is None or p['top'] < y1)]
        if not no_bloco:
            continue
        r = no_bloco[0]
        candidatos: List[Tuple[float, str]] = []
        for zoom in (3.0, 3.5, 4.0):
            img = _banda(pg, zoom, 3.0, r['l'] - 0.3 * r['w'], r['top'] + r['h'],
                         r['l'] + 2.6 * r['w'], r['top'] + 3.4 * r['h'])
            m = _RE_FONE.search(_ler(img, 7))
            if m:
                candidatos.append((zoom, re.sub(r'\)\s*', ') ', m.group(0))))
        fone = _voto_distinto_zoom(candidatos)
        if fone:
            saida.append(f'FEIRANAC_FONE_{papel}: {fone}')
    return saida


def _pagina_para_recortes(page, angle: int, texto_base: str) -> _Pagina:
    """Pagina dos recortes. Modo corrigido (inclinacao medida + risco vertical
    branqueado) SO no scan integro com inclinacao >= INCLINACAO_MINIMA ou com
    risco vertical do scanner; qualquer outra pagina (a foto cortada do
    template original, o scan reto e limpo) segue com o render de sempre."""
    if not eh_scan_integro(texto_base):
        return _Pagina(page, angle)
    try:
        img = _render(page, 1.0, angle)
        inclinacao = estimar_inclinacao(img)
        riscos = bool(colunas_de_risco_vertical(img))
    except (OSError, ValueError, RuntimeError, ImportError) as exc:
        logger.warning('Feira NFS-e Nacional: estimativa de inclinacao indisponivel (%s)', exc)
        return _Pagina(page, angle)
    if abs(inclinacao) < INCLINACAO_MINIMA:
        inclinacao = 0.0
    return _Pagina(page, angle, inclinacao=inclinacao, riscos=riscos)


def recortar_template(page, angle: int, texto_base: str) -> str:
    """Recortes dedicados do template; linhas sinteticas `FEIRANAC_*`.

    Cada sub-leitura e independente: a falha de uma (Tesseract/E-S) apenas a
    omite e o extrator cai no texto base ou em sentinela + aviso."""
    saida: List[str] = []
    try:
        _ocr_libs()
        pg = _pagina_para_recortes(page, angle, texto_base)
        if pg.corrigida:
            saida.append(f'FEIRANAC_CORRECAO: inclinacao={pg.inclinacao:+.2f} riscos={int(pg.riscos)}')
        img_ref = pg.render(3.0)
        palavras = _palavras(img_ref)
        h_pagina = img_ref.size[1]
    except (OSError, ValueError, RuntimeError, ImportError) as exc:
        logger.warning('Feira NFS-e Nacional: recortes indisponiveis (%s)', exc)
        return ''
    for nome, leitor in (
        ('chave', lambda: _recorte_chave(pg, palavras, h_pagina, texto_base)),
        ('enderecos/cnpj', lambda: _recorte_enderecos_e_cnpjs(pg, palavras)),
        ('cnae', lambda: _recorte_cnae(pg, palavras)),
        ('valores', lambda: _recorte_valores(pg, palavras)),
        ('descricao', lambda: _recorte_descricao(pg, palavras)),
    ):
        try:
            saida.extend(leitor())
        except (OSError, ValueError, RuntimeError, IndexError, KeyError) as exc:
            logger.warning('Feira NFS-e Nacional: recorte "%s" falhou (%s)', nome, exc)
    # Só no scan íntegro (cabeçalho da descrição lido inteiro): a foto cortada
    # do template original segue exatamente com os recortes acima.
    if scan_sem_corte(ler_marcadores('\n'.join(saida))):
        leitores = [
            ('descricao scan', lambda: _recorte_descricao_scan(pg, palavras)),
            ('grades', lambda: _recorte_grades(pg, palavras)),
        ]
        if pg.corrigida:
            leitores += [
                ('iss retido', lambda: _recorte_iss_retido(pg, palavras)),
                ('contatos', lambda: _recorte_contatos(pg, palavras)),
            ]
        for nome, leitor in leitores:
            try:
                saida.extend(leitor())
            except (OSError, ValueError, RuntimeError, IndexError, KeyError) as exc:
                logger.warning('Feira NFS-e Nacional: recorte "%s" falhou (%s)', nome, exc)
    return '\n'.join(saida) + ('\n' if saida else '')
