"""DANFSe v2.0 (`LAYOUT_NACIONAL_REFORMA`) ESCANEADA cuja leitura da página
inteira sai POR LINHA da grade (rótulos das 4 colunas numa linha, os 4 valores
na seguinte), com as duas entidades legíveis.

Achado real 2026-12-10, Simões Filho/BA, NFS-e nº 2600000001092, SOTREQ S/A
-> SINAL CONSTRUTORA LTDA (PDF só imagem). A reconstrução pela grade
(`SPPdfExtractor._ocr_celulas_danfse_v2`) só rodava quando a leitura original
NÃO identificava as duas entidades; aqui elas saem certas, mas os valores não:
"BC ISSQN Alíquota Aplicada Retenção do ISSQN ISSQN Apurado" numa linha e
"R$ 8.348,02 3,00% Não Retido R$ 250,44" na seguinte — BC ISSQN 8,35, ISSQN
Apurado 8.348,02, INSS/contribuições sociais zerados, líquido = bruto, e-mail
colado no bairro ("CIA SUL daniel beloGdsotreg com.br") e discriminação
genérica.

Divisão de trabalho:

* `valores_fecham(base, aliquota, iss)`: o juiz da troca no `_ocr_page` — a
  leitura reconstruída pela grade só substitui a original quando a original
  NÃO fecha BC x alíquota = ISSQN Apurado e a reconstruída fecha. Nota cuja
  leitura original já fecha (ou não tem os três valores) não muda.
* `reler_descricao(page)`: relê a linha abaixo de "Descrição do Serviço" num
  recorte, em vários zooms, com e sem binarização (PSM 7), e vota TOKEN a
  TOKEN (`votar_descricao`). Devolve as linhas sintéticas `DFV2GR_*`.
* `descricao(t)`: a discriminação votada e o aviso com os códigos em que as
  leituras divergiram (nada é "corrigido" sem leitura: vale a maioria).

O marcador `MARC_GRADE` (anexado sempre que a troca acontece) habilita, no
`_extrair_valores`, as leituras tolerantes de "Contribuições Sociais -" (sem
"Retidas") e "VALOR LÍQUIDO DA NF S-e" — aceitas só quando fecham com o
"Total das Retenções" / serviço - retenções impressos.
"""
import re
from collections import Counter
from typing import Dict, List, Optional, Tuple

MARC_GRADE = 'DFV2GR_GRADE_RECONSTRUIDA: valores'
MARC_DESCRICAO = 'DFV2GR_DESCRICAO:'
MARC_DESCRICAO_DIVERGENCIAS = 'DFV2GR_DESCRICAO_DIVERGENCIAS:'


def valores_fecham(base: float, aliquota: float, iss: float) -> bool:
    """BC ISSQN x alíquota = ISSQN Apurado (centavo de tolerância). Sem os
    três valores não há juízo: False."""
    if not (base and aliquota and iss):
        return False
    return abs(round(base * aliquota + 1e-9, 2) - iss) <= 0.011


def eh_grade_reconstruida(t: str) -> bool:
    return bool(t) and MARC_GRADE in t


# --------------------------------------------------------------------------
# Votação token a token (sem imagem: testável com as leituras em texto)
# --------------------------------------------------------------------------

_PONT = ':.;,'


def votar_descricao(leituras: List[Tuple[int, Optional[int], str]]) -> Optional[Tuple[str, List[str]]]:
    """`leituras` = [(zoom, limiar ou None, texto)]. Usa as leituras com o
    número de tokens mais frequente; em cada posição vence o token (sem
    pontuação final) lido em pelo menos 2 zooms distintos e com vantagem
    estrita sobre o 2º colocado — senão, nada (None). A pontuação final
    (":") vem das leituras SEM binarização (a binarização apaga os dois
    pontos). Devolve (linha, divergências): os tokens com dígito em que
    alguma leitura discordou ("323-010LN3 (também lido 323-01QLN3)")."""
    linhas = []
    for zoom, limiar, txt in leituras:
        toks = ((txt or '').strip().split('\n')[0]).split()
        if toks:
            linhas.append((zoom, limiar, toks))
    if not linhas:
        return None
    n_cont = Counter(len(toks) for _, _, toks in linhas).most_common(2)
    if len(n_cont) > 1 and n_cont[0][1] == n_cont[1][1]:
        return None
    n = n_cont[0][0]
    sel = [x for x in linhas if len(x[2]) == n]
    if len({z for z, _, _ in sel}) < 2:
        return None
    saida, divergencias = [], []
    for i in range(n):
        votos: Dict[str, set] = {}
        cont: Counter = Counter()
        for zoom, _, toks in sel:
            k = toks[i].rstrip(_PONT)
            if k:
                votos.setdefault(k, set()).add(zoom)
                cont[k] += 1
        ordem = cont.most_common(2)
        if not ordem:
            return None
        k, qt = ordem[0]
        if len(votos[k]) < 2 or (len(ordem) > 1 and ordem[1][1] >= qt):
            return None
        sem_bin = [toks[i] for _, lim, toks in sel if lim is None and toks[i].rstrip(_PONT) == k]
        com_dp = sum(1 for tk in sem_bin if tk.endswith(':'))
        saida.append(k + (':' if sem_bin and com_dp * 2 > len(sem_bin) else ''))
        if any(c.isdigit() for c in k):
            outros = sorted(x for x in cont if x != k)
            if outros:
                divergencias.append(f"{k} (também lido {' / '.join(outros)})")
    return ' '.join(saida), divergencias


# --------------------------------------------------------------------------
# Releitura por recorte (imagem) — chamada no `_ocr_page`
# --------------------------------------------------------------------------

_ZOOM_PAGINA = 3.0
_ZOOMS = (3, 4, 5, 6, 8)
_LIMIARES = (None, 200)


def reler_descricao(page) -> str:
    """Relê a 1ª linha abaixo do rótulo "Descrição do Serviço" (célula de
    largura total) e devolve as linhas sintéticas `DFV2GR_DESCRICAO*`
    ('' quando a votação não confirma)."""
    try:
        import io
        import pymupdf
        import pytesseract
        from PIL import Image

        pix = page.get_pixmap(matrix=pymupdf.Matrix(_ZOOM_PAGINA, _ZOOM_PAGINA))
        img = Image.open(io.BytesIO(pix.tobytes('png')))
        d = pytesseract.image_to_data(img, lang='por', output_type=pytesseract.Output.DICT)
        por_linha: Dict[tuple, list] = {}
        for i, txt in enumerate(d['text']):
            if txt.strip():
                k = (d['block_num'][i], d['par_num'][i], d['line_num'][i])
                por_linha.setdefault(k, []).append((d['left'][i], d['top'][i], d['height'][i], txt.strip()))
        rotulo = None
        for ws in por_linha.values():
            ws.sort()
            for j, w in enumerate(ws[:-2]):
                if w[3].startswith('Descri') and ws[j + 1][3] == 'do' and ws[j + 2][3].startswith('Servi'):
                    if rotulo is None or w[1] < rotulo[1]:
                        rotulo = w
        if not rotulo:
            return ''
        x0, y0 = rotulo[0], rotulo[1] + rotulo[2]
        rect = pymupdf.Rect((x0 - 6) / _ZOOM_PAGINA, (y0 + 2) / _ZOOM_PAGINA,
                            (img.size[0] - 90) / _ZOOM_PAGINA, (y0 + 40) / _ZOOM_PAGINA)
        leituras = []
        for zoom in _ZOOMS:
            p = page.get_pixmap(matrix=pymupdf.Matrix(zoom, zoom), clip=rect)
            cinza = Image.open(io.BytesIO(p.tobytes('png'))).convert('L')
            for limiar in _LIMIARES:
                im = cinza if limiar is None else cinza.point(lambda v, lim=limiar: 0 if v < lim else 255)
                leituras.append((zoom, limiar, pytesseract.image_to_string(im, lang='por', config='--psm 7')))
        votado = votar_descricao(leituras)
        if not votado:
            return ''
        linha, divergencias = votado
        out = [f'{MARC_DESCRICAO} {linha}']
        if divergencias:
            out.append(f'{MARC_DESCRICAO_DIVERGENCIAS} {"; ".join(divergencias)}')
        return '\n'.join(out)
    except Exception:
        return ''


# --------------------------------------------------------------------------
# Texto — chamado no `parse`
# --------------------------------------------------------------------------

def _marcador(t: str, marc: str) -> Optional[str]:
    m = re.search(r'^' + re.escape(marc) + r'[ \t]*(.+?)[ \t]*$', t or '', re.MULTILINE)
    return m.group(1) if m else None


def descricao(t: str) -> Optional[Tuple[str, List[str]]]:
    """(discriminação votada, avisos) ou None sem releitura confirmada."""
    linha = _marcador(t, MARC_DESCRICAO)
    if not linha:
        return None
    aviso = ("Discriminação lida por OCR (releitura do recorte da \"Descrição do Serviço\", "
             "votação entre zooms)")
    div = _marcador(t, MARC_DESCRICAO_DIVERGENCIAS)
    if div:
        aviso += f"; leituras divergentes em: {div} - confira os códigos no documento"
    return linha, [aviso]
