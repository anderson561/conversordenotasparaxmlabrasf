"""Discriminação DATILOGRAFADA da NFS-e de São Paulo escaneada com anotações
manuscritas sobre o quadro "DISCRIMINAÇÃO DE SERVIÇOS".

Achado real 2026-12-10 (nota nº 00001122, ACTUAL VENTURES CONSULTORIA LTDA ->
UNIAO PARTICIPACOES LTDA): o prestador digita a discriminação em fonte
monoespaçada (Courier), alinhada à margem esquerda do quadro; quem recebeu a
nota escreveu a caneta, no meio do quadro, "Mandei pra ... valor líquido R$
..." e "Em mesa distribuída". A leitura de página inteira mistura as duas
coisas ("VALOR BRUTO - R$ 17.376,67 . MAG AL a ...") - a anotação não faz
parte da nota.

O que separa uma da outra é a GEOMETRIA da fonte monoespaçada: toda linha
datilografada começa na margem esquerda do quadro e suas palavras ficam a um
espaço de caractere umas das outras; a letra de mão começa longe da margem
ou depois de um vão de vários caracteres, e o Tesseract a lê com confiança
baixa. Cada leitura (zoom x binarização) devolve só as linhas datilografadas;
o texto final de cada linha sai por votação palavra a palavra entre as
leituras. Linha sem maioria em alguma palavra é omitida e contada (vira aviso
no extrator) - nunca se completa uma palavra que as leituras não confirmaram.

Tudo aqui é função pura sobre o dicionário do `image_to_data` (testável sem
OCR), exceto `ler_faixa`, que faz as leituras via Tesseract. O resultado vai
para o texto da página como linhas sintéticas `SP2DISC_DATILO: ...`.
"""

from __future__ import annotations

import io
import math
import re
from collections import Counter
from statistics import median
from typing import Dict, List, Optional, Sequence, Tuple

MARCA_LINHA = 'SP2DISC_DATILO'
MARCA_INCERTAS = 'SP2DISC_DATILO_INCERTAS'

# Leituras independentes da mesma tinta: zoom x limiar de binarização (None =
# tons de cinza). Medido na nota nº 00001122: nenhum par único lê todas as
# linhas certo ("CSRF" sai "CSRE", "(4,65%)" sai "(4,695)" em parte delas),
# mas a maioria por palavra acerta todas.
LEITURAS = tuple((zoom, limiar) for zoom in (3.0, 4.0, 5.0, 6.0, 8.0) for limiar in (None, 190))

# Margem/vãos em múltiplos da largura de um caractere monoespaçado.
_MARGEM_CHARS = 3.0
_VAO_CHARS = 3.0
# Palavra fora das linhas datilografadas com confiança abaixo disto conta como
# indício de manuscrito; a página só é tratada com ao menos este número delas
# em cada leitura.
_CONF_MANUSCRITO = 60
_MIN_PALAVRAS_MANUSCRITO = 4

# Perfil para discriminação em fonte PROPORCIONAL (não Courier), com a 2ª
# linha recuada e o valor em colunas tabuladas — achado real 2026-12-17,
# NFS-e de São Paulo nº 1088438 emitida pela SKYTEF (`Scan2026-12-17_083635.pdf`
# pág. 3): "LICENCIAMENTO DO USO..." começa ~3,6 caracteres à direita da
# margem e "R$   110,00" fica a 3-7 caracteres de "pago:"; a anotação a caneta
# no fim da última linha sai com confiança < 70 em todas as leituras.
PERFIL_PROPORCIONAL = {'margem_chars': 4.5, 'conf_cauda': 70}

_BORDA_INICIAL = re.compile(r'^[|\[\]\'"“”‘’`]+')
_SO_PONTUACAO = re.compile(r'^[\W_]+$')


def _palavras(data: Dict[str, list], escala: float) -> List[Tuple[tuple, float, float, float, float, str]]:
    """(linha, x, y, largura, conf, texto) em coordenadas do zoom de referência."""
    out = []
    for k, texto in enumerate(data.get('text', [])):
        texto = (texto or '').strip()
        if not texto:
            continue
        chave = (data['block_num'][k], data['par_num'][k], data['line_num'][k])
        out.append((chave, data['left'][k] / escala, data['top'][k] / escala,
                    data['width'][k] / escala, float(data['conf'][k]), texto))
    return out


def largura_caractere(data: Dict[str, list], escala: float) -> Optional[float]:
    """Largura de um caractere (mediana de largura/len das palavras de
    confiança alta com 3+ caracteres) - `None` sem amostra suficiente."""
    amostra = [w / len(t) for _c, _x, _y, w, conf, t in _palavras(data, escala)
               if conf >= 85 and len(t) >= 3 and not _SO_PONTUACAO.match(t)]
    return median(amostra) if len(amostra) >= 5 else None


def linhas_datilografadas(data: Dict[str, list], escala: float, largura_img: float,
                          cw: float, margem_chars: float = _MARGEM_CHARS,
                          conf_cauda: Optional[float] = None) -> Tuple[List[Tuple[float, List[str]]], int]:
    """Linhas datilografadas de UMA leitura e o número de palavras de
    confiança baixa fora delas (indício de manuscrito).

    Linha datilografada: a 1ª palavra (depois da borda "|"/"[" do quadro)
    começa até `margem_chars` caracteres da margem mais à esquerda da
    leitura; as palavras seguintes entram enquanto o vão até a anterior for de
    no máximo `_VAO_CHARS` caracteres. O resto é "fora".

    `conf_cauda` (fonte PROPORCIONAL com colunas alinhadas por tabulação,
    ver `PERFIL_PROPORCIONAL`): um vão maior não corta a linha quando TODAS
    as palavras dali até o fim dela têm confiança >= `conf_cauda` — o valor
    tabulado ("Valor liquido a ser pago:   R$   110,00") é lido com
    confiança alta; a letra de mão depois do texto, não."""
    por_linha: Dict[tuple, list] = {}
    for chave, x, y, w, conf, t in _palavras(data, escala):
        por_linha.setdefault(chave, []).append((x, y, w, conf, t))
    borda_direita = largura_img * 0.92

    candidatas = []
    for ws in por_linha.values():
        ws.sort()
        # Bordas do quadro (tokens só de "|", "[" ...) no início da linha.
        while ws and _BORDA_INICIAL.sub('', ws[0][4]) == '':
            ws = ws[1:]
        if not ws:
            continue
        x0, y0, w0, conf0, t0 = ws[0]
        n_borda = len(t0) - len(_BORDA_INICIAL.sub('', t0))
        ws[0] = (x0 + n_borda * cw, y0, w0 - n_borda * cw, conf0, _BORDA_INICIAL.sub('', t0))
        candidatas.append(ws)
    if not candidatas:
        return [], 0
    margem = min(ws[0][0] for ws in candidatas if ws[0][3] >= 60) if any(
        ws[0][3] >= 60 for ws in candidatas) else min(ws[0][0] for ws in candidatas)

    linhas, fora = [], []
    for ws in candidatas:
        if ws[0][0] > margem + margem_chars * cw:
            fora.extend(ws)
            continue
        dentro = [ws[0]]
        for i in range(1, len(ws)):
            ant = dentro[-1]
            if ws[i][0] - (ant[0] + ant[2]) > _VAO_CHARS * cw and not (
                    conf_cauda is not None and all(w[3] >= conf_cauda for w in ws[i:])):
                fora.extend(ws[i:])
                break
            dentro.append(ws[i])
        tokens = [t for _x, _y, _w, _c, t in dentro]
        if any(re.search(r'\w', t) for t in tokens):
            linhas.append((median(y for _x, y, _w, _c, _t in dentro), tokens))
    n_fora = sum(1 for x, _y, _w, conf, t in fora
                 if conf < _CONF_MANUSCRITO and x < borda_direita and len(re.findall(r'\w', t)) >= 1
                 and not _SO_PONTUACAO.match(t))
    linhas.sort()
    return linhas, n_fora


def normalizar_tokens(tokens: Sequence[str]) -> List[str]:
    """Junta o decimal que o OCR separa ("16.308, 02" -> "16.308,02")."""
    texto = ' '.join(tokens)
    texto = re.sub(r'(\d),\s+(\d{2})(?!\d)', r'\1,\2', texto)
    return texto.split()


def votar_linhas(leituras: Sequence[Sequence[Tuple[float, List[str]]]],
                 altura_linha: float) -> Tuple[List[str], int]:
    """Alinha as linhas das leituras pela altura (tolerância de 60% da altura
    de uma linha) e vota palavra a palavra. Uma linha só existe se aparecer em
    pelo menos metade das leituras; dentre as leituras com o número de
    palavras mais comum, cada posição precisa de >= 2 votos e maioria
    estrita. Devolve (linhas aceitas em ordem, número de linhas incertas)."""
    n_leituras = len(leituras)
    todas = sorted((y, i, normalizar_tokens(toks)) for i, linhas in enumerate(leituras)
                   for y, toks in linhas)
    grupos: List[List[tuple]] = []
    for item in todas:
        if grupos and abs(item[0] - median(g[0] for g in grupos[-1])) <= altura_linha * 0.6:
            grupos[-1].append(item)
        else:
            grupos.append([item])

    aceitas, incertas = [], 0
    for grupo in grupos:
        por_leitura: Dict[int, List[str]] = {}
        for _y, i, toks in grupo:
            por_leitura.setdefault(i, toks)
        if len(por_leitura) < math.ceil(n_leituras / 2):
            continue
        contagem = Counter(len(t) for t in por_leitura.values())
        (n_tok, _), *_ = contagem.most_common()
        candidatas = [t for t in por_leitura.values() if len(t) == n_tok]
        palavras = []
        for pos in range(n_tok):
            votos = Counter(t[pos] for t in candidatas).most_common()
            vencedor, n = votos[0]
            if n < 2 or (len(votos) > 1 and votos[1][1] == n):
                palavras = None
                break
            palavras.append(vencedor)
        if palavras is None:
            incertas += 1
            continue
        aceitas.append(' '.join(palavras))
    return aceitas, incertas


def marcas(linhas: Sequence[str], incertas: int) -> str:
    """Linhas sintéticas para o texto da página."""
    out = [f'{MARCA_LINHA}: {ln}' for ln in linhas]
    if incertas:
        out.append(f'{MARCA_INCERTAS}: {incertas}')
    return '\n'.join(out) + ('\n' if out else '')


def discriminacao_das_marcas(texto: str) -> Optional[str]:
    linhas = re.findall(rf'^{MARCA_LINHA}: (.+)$', texto or '', re.MULTILINE)
    return ' '.join(ln.strip() for ln in linhas) or None


def incertas_das_marcas(texto: str) -> int:
    m = re.search(rf'^{MARCA_INCERTAS}: (\d+)$', texto or '', re.MULTILINE)
    return int(m.group(1)) if m else 0


def ler_faixa(page, angle: int, y0_ref: float, y1_ref: float, zoom_ref: float = 3.0,
              perfil: Optional[Dict[str, float]] = None) -> str:
    """Lê a faixa vertical [y0_ref, y1_ref] (coordenadas no `zoom_ref`) nas
    `LEITURAS` e devolve as marcas, ou "" quando a faixa não tem indício de
    manuscrito na 1ª leitura e na maioria delas (notas sem anotação ficam
    exatamente como antes). `perfil`: parâmetros extras de
    `linhas_datilografadas` (ex.: `PERFIL_PROPORCIONAL`)."""
    import pymupdf
    import pytesseract
    from PIL import Image

    leituras, alturas, com_manuscrito = [], [], 0
    cache = {}
    for zoom, limiar in LEITURAS:
        escala = zoom / zoom_ref
        if zoom not in cache:
            pix = page.get_pixmap(matrix=pymupdf.Matrix(zoom, zoom))
            img = Image.open(io.BytesIO(pix.tobytes('png')))
            if angle:
                img = img.rotate(-angle, expand=True)
            img = img.convert('L')
            cache[zoom] = img.crop((0, int(y0_ref * escala), img.size[0], int(y1_ref * escala)))
        recorte = cache[zoom]
        if limiar is not None:
            recorte = recorte.point(lambda p, lim=limiar: 255 if p > lim else 0)
        data = pytesseract.image_to_data(recorte, lang='por', config='--psm 6',
                                         output_type=pytesseract.Output.DICT)
        cw = largura_caractere(data, escala)
        if cw is None:
            leituras.append([])
            continue
        linhas, n_fora = linhas_datilografadas(data, escala, recorte.size[0] / escala, cw, **(perfil or {}))
        if n_fora >= _MIN_PALAVRAS_MANUSCRITO:
            com_manuscrito += 1
        elif not leituras:
            return ''
        leituras.append(linhas)
        alturas.extend(data['height'][k] / escala for k, t in enumerate(data['text'])
                       if (t or '').strip() and float(data['conf'][k]) >= 85)
    if com_manuscrito * 2 <= len(LEITURAS) or not alturas:
        return ''
    linhas, incertas = votar_linhas(leituras, median(alturas))
    if not linhas:
        return ''
    return marcas(linhas, incertas)
