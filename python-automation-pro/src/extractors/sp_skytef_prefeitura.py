"""NFS-e da PREFEITURA DE SÃO PAULO emitida pela SKYTEF e escaneada.

Achado real 2026-12-17, nota nº 1088438 (SKYTEF SOLUÇÕES EM CAPTURA DE
TRANSAÇÕES LTDA, CNPJ 04.988.631/0001-11 -> RG RESTAURANTE LTDA,
`Scan2026-12-17_083635.pdf` pág. 3). É o template oficial do município (não a
fatura Qive de `LAYOUT_SP_SKYTEF`), mas impresso pelo sistema do emitente com
três diferenças que a leitura do SP escaneado não previa:

- Endereços em COLUNAS tabuladas, sem " - " entre logradouro/número, bairro e
  CEP ("Endereço: AV DAS NAÇÕES UNIDAS    14171    VILA GERTRUDES  CEP: ...");
  a fonte condensada em negrito ainda cola palavras na leitura de página
  inteira ("VILAGERTRUDES", "RGRESTAURANTE LTDA").
- Código de Verificação impresso SEM hífen ("4ITZ5BMD").
- Discriminação em fonte proporcional, com a 2ª linha recuada e o valor
  tabulado (ver `sp_discriminacao_datilografada.PERFIL_PROPORCIONAL`).

Tudo aqui é gated pelo CNPJ da SKYTEF numa página do SP escaneado — nenhuma
outra nota passa por este módulo. Funções puras, exceto
`ler_linhas_entidades`, que faz as releituras via Tesseract.
"""
import io
import re
from collections import Counter
from statistics import median
from typing import Dict, List, Optional

_CNPJ_SKYTEF = re.compile(r'04\.?988\.?631[/.]?0001-?11')
_CEP = re.compile(r'^\d{5}-\d{3}$')
_EMAIL = re.compile(r'^[\w.+-]+@[\w-]+(?:\.[\w-]+)+$')

# Código de Verificação sem hífen, recuperado do recorte do cabeçalho.
MARCA_CODIGO = 'SP2_COD_VERIF_SEM_HIFEN:'

# Subitem 1.05 da lista da LC 116/2003 — o ÚNICO cujo texto é este.
_TEXTO_ITEM_105 = re.compile(
    r'^(\d)\.05(?=\s*-\s*Licenciamento\s+ou\s+cess[ãa]o\s+de\s+direito\s+de\s+uso\s+de\s+'
    r'programas\s+de\s+computa[çc][ãa]o)', re.IGNORECASE)


def eh_nota_skytef(texto: str) -> bool:
    return bool(_CNPJ_SKYTEF.search(texto or ''))


# "§ 1º do art. 714" — o "§" sai "8"/"$"/"S" em toda leitura.
_PARAGRAFO = re.compile(r'(?<=conforme )[8$S](?= 1º do art\.)')


def corrigir_discriminacao(discriminacao: str) -> str:
    """Duas trocas, cada uma confirmada pelo próprio texto da nota:

    - "4.05-Licenciamento ou cessão de direito de uso de programas de
      computação." -> "1.05-...": o "1" em negrito sai "4" em toda leitura
      (zoom 4-12, por/eng), mas o texto que segue é literalmente o do subitem
      1.05 da LC 116 (o 4.05 é "Acupuntura").
    - "conforme 8 1º do art." -> "conforme § 1º do art.".

    Qualquer outro texto fica como lido."""
    if not discriminacao:
        return discriminacao
    m = _TEXTO_ITEM_105.match(discriminacao)
    if m and m.group(1) != '1':
        discriminacao = '1' + discriminacao[1:]
    return _PARAGRAFO.sub('§', discriminacao)


def codigo_sem_hifen_valido(cod: str) -> bool:
    """8 caracteres A-Z/0-9 com ao menos uma letra e um dígito (nunca o
    número de 21 dígitos impresso sob o brasão)."""
    return bool(re.fullmatch(r'[A-Z0-9]{8}', cod or '')) and bool(
        re.search(r'[A-Z]', cod)) and bool(re.search(r'\d', cod))


def votar(candidatos: List[str], min_votos: int = 2) -> Optional[str]:
    cont = Counter(c for c in candidatos if c)
    if not cont:
        return None
    ordem = cont.most_common(2)
    (topo, n), segundo = ordem[0], (ordem[1][1] if len(ordem) > 1 else 0)
    return topo if n >= min_votos and n > segundo else None


def descolar(texto: str) -> str:
    """Descola o que a fonte condensada cola de forma inequívoca: o tipo de
    logradouro "AV" do artigo plural seguinte ("AVDAS" -> "AV DAS"; "AVDA"
    é abreviatura de Avenida e fica) e o sufixo
    societário "LTDA" da palavra anterior ("RESTAURANTELTDA")."""
    texto = re.sub(r'^AV(?=D[AO]S\b)', 'AV ', texto)
    texto = re.sub(r'(?<=[A-ZÀ-Ý])LTDA\b', ' LTDA', texto)
    return re.sub(r'\s{2,}', ' ', texto).strip()


def colunas(palavras: List[tuple], vao_min: float) -> List[List[tuple]]:
    """Agrupa as palavras (x, y, largura, altura, texto) de uma linha em
    colunas separadas por vãos maiores que `vao_min`."""
    cols: List[List[tuple]] = []
    for w in sorted(palavras):
        if cols and w[0] - (cols[-1][-1][0] + cols[-1][-1][2]) <= vao_min:
            cols[-1].append(w)
        else:
            cols.append([w])
    return cols


def montar_endereco(valores: List[str], cep: str) -> Optional[str]:
    """Colunas de valor (sem rótulo e sem CEP) -> linha no formato que o
    parser do SP escaneado entende: "<logradouro> <número>[, compl] -
    <bairro> - CEP: <cep>". A última coluna é o bairro."""
    valores = [v for v in valores if v]
    if len(valores) < 2:
        return None
    return f"Endereço: {' '.join(valores[:-1])} - {valores[-1]} - CEP: {cep}"


def _normaliza(linha: str) -> str:
    return ' '.join((linha or '').split())


def _ler(page, clip, zooms=(4.0, 5.0, 6.0, 8.0), lang: str = 'por') -> List[str]:
    import pymupdf
    import pytesseract
    from PIL import Image
    leituras = []
    for zoom in zooms:
        try:
            pix = page.get_pixmap(matrix=pymupdf.Matrix(zoom, zoom), clip=clip)
            img = Image.open(io.BytesIO(pix.tobytes('png')))
            leituras.append(_normaliza(pytesseract.image_to_string(img, lang=lang, config='--psm 7')))
        except Exception:
            continue
    return leituras


def dados_pagina(page, zoom_ref: float = 3.0) -> dict:
    """`image_to_data` da página inteira no zoom de referência."""
    import pymupdf
    import pytesseract
    from PIL import Image
    pix = page.get_pixmap(matrix=pymupdf.Matrix(zoom_ref, zoom_ref))
    img = Image.open(io.BytesIO(pix.tobytes('png')))
    data = pytesseract.image_to_data(img, lang='por', output_type=pytesseract.Output.DICT)
    data['_largura'], data['_altura'] = img.size
    return data


def ler_codigo_sem_hifen(page, data: dict, zoom_ref: float = 3.0) -> Optional[str]:
    """Código de Verificação sem hífen: token de 8 caracteres logo abaixo do
    rótulo "Verificação" no canto superior direito, relido isolado em zoom
    6/8/10 (por e eng) e decidido por maioria (`votar`). `None` sem rótulo,
    sem token na forma certa ou sem maioria."""
    import pymupdf
    import pytesseract
    from PIL import Image
    textos = [(t or '').strip() for t in data['text']]
    larg, alt = data['_largura'], data['_altura']
    i_rot = next((i for i, t in enumerate(textos) if re.match(r'Verifica', t)
                  and data['left'][i] > larg * 0.6 and data['top'][i] < alt * 0.15), None)
    if i_rot is None:
        return None
    y_rot, h_rot = data['top'][i_rot], data['height'][i_rot]
    i_cod = next((i for i, t in enumerate(textos) if codigo_sem_hifen_valido(t)
                  and data['left'][i] > larg * 0.6
                  and y_rot + h_rot * 0.5 < data['top'][i] < y_rot + h_rot * 4), None)
    if i_cod is None:
        return None
    m = 8
    clip = pymupdf.Rect((data['left'][i_cod] - m) / zoom_ref, (data['top'][i_cod] - m) / zoom_ref,
                        (data['left'][i_cod] + data['width'][i_cod] + m) / zoom_ref,
                        (data['top'][i_cod] + data['height'][i_cod] + m) / zoom_ref)
    leituras = []
    for zoom in (6.0, 8.0, 10.0):
        img = Image.open(io.BytesIO(page.get_pixmap(matrix=pymupdf.Matrix(zoom, zoom), clip=clip).tobytes('png')))
        for lang in ('por', 'eng'):
            try:
                lido = re.sub(r'\s', '', pytesseract.image_to_string(img, lang=lang, config='--psm 7'))
            except Exception:
                lido = ''
            leituras.append(lido if codigo_sem_hifen_valido(lido) else None)
    return votar(leituras)


def ler_linhas_entidades(page, data: dict, zoom_ref: float = 3.0) -> Dict[str, str]:
    """{linha lida na página inteira: linha reescrita} para as duas linhas
    "Endereço:" (prestador e tomador) e as linhas "Nome/Razão Social:" e
    "... E-mail:" do tomador (e-mail só quando a maioria tem forma de e-mail; lido com o modelo
    'eng' - o 'por' troca o "@" por "Q)"/"Gd"/"(O" em todo zoom).
    Cada coluna/valor é relido isolado em zoom 4/5/6/8 (PSM 7) e decidido
    por maioria (>= 2 e vantagem estrita); sem maioria, fica a leitura de
    página inteira daquela coluna. Página girada não é tratada (vazio)."""
    import pymupdf
    linhas: Dict[tuple, List[tuple]] = {}
    y_tomador = y_interm = None
    for k, t in enumerate(data['text']):
        t = (t or '').strip()
        if not t:
            continue
        palavra = (data['left'][k], data['top'][k], data['width'][k], data['height'][k], t)
        linhas.setdefault((data['block_num'][k], data['par_num'][k], data['line_num'][k]), []).append(palavra)
        if y_tomador is None and re.match(r'TOMADOR', t):
            y_tomador = data['top'][k]
        if y_interm is None and re.match(r'INTERMEDI', t):
            y_interm = data['top'][k]

    def clip_de(ws, margem=6):
        x0 = min(w[0] for w in ws) - margem
        x1 = max(w[0] + w[2] for w in ws) + margem
        y0 = min(w[1] for w in ws) - margem
        y1 = max(w[1] + w[3] for w in ws) + margem
        return pymupdf.Rect(x0 / zoom_ref, y0 / zoom_ref, x1 / zoom_ref, y1 / zoom_ref)

    trocas: Dict[str, str] = {}
    for ws in linhas.values():
        ws = sorted(ws)
        original = ' '.join(w[4] for w in ws)
        if re.match(r'Endere', ws[0][4]):
            i_cep = next((i for i, w in enumerate(ws) if _CEP.match(w[4])), None)
            if i_cep is None or i_cep < 3 or not re.match(r'CEP', ws[i_cep - 1][4]):
                continue
            valores_ws = ws[1:i_cep - 1]
            alt = median(w[3] for w in ws)
            cols = colunas(valores_ws, vao_min=alt * 1.5)
            valores = []
            for col in cols:
                lido = votar(_ler(page, clip_de(col)))
                valores.append(descolar(lido or ' '.join(w[4] for w in col)))
            nova = montar_endereco(valores, ws[i_cep][4])
            if nova:
                trocas[original] = nova
        elif y_tomador is not None and ws[0][1] > y_tomador and (y_interm is None or ws[0][1] < y_interm) \
                and any(re.match(r'E-?mail:', w[4], re.IGNORECASE) for w in ws):
            i_rot = next(i for i, w in enumerate(ws) if re.match(r'E-?mail:', w[4], re.IGNORECASE))
            if i_rot + 1 >= len(ws):
                continue
            lido = votar([re.sub(r'\s', '', x) for x in _ler(page, clip_de(ws[i_rot + 1:]), lang='eng')])
            if lido and _EMAIL.match(lido):
                trocas[original] = f"{' '.join(w[4] for w in ws[:i_rot + 1])} {lido}"
        elif re.match(r'Nome/Raz', ws[0][4]) and y_tomador is not None and ws[0][1] > y_tomador \
                and (y_interm is None or ws[0][1] < y_interm):
            i_val = next((i for i, w in enumerate(ws) if w[4].endswith(':')), None)
            if i_val is None or i_val + 1 >= len(ws):
                continue
            valor_ws = ws[i_val + 1:]
            lido = votar(_ler(page, clip_de(valor_ws)))
            razao = descolar(lido or ' '.join(w[4] for w in valor_ws))
            trocas[original] = f"{' '.join(w[4] for w in ws[:i_val + 1])} {razao}"
    return trocas


def aplicar_trocas(texto: str, trocas: Dict[str, str]) -> str:
    """Troca cada linha do texto cuja forma normalizada é uma das chaves."""
    if not trocas:
        return texto
    normal = {_normaliza(k): v for k, v in trocas.items()}
    saida = []
    for linha in texto.split('\n'):
        saida.append(normal.get(_normaliza(linha), linha))
    return '\n'.join(saida)
