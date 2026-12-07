"""DANFSe v2.0 de Fortaleza/CE gerada pelo "Sistema Próprio do Município",
ESCANEADA (`LAYOUT_NACIONAL_REFORMA`).

Achado real 2026-12-07, MEDISERVICE OPERADORA DE PLANOS DE SAUDE S.A. ->
SINDICATO DOS DELEGADOS DE CARREIRA DO ESTADO, notas nº 12901 e nº 19900
(PDFs só imagem). A grade é a da DANFSe v2.0 nacional, mas o gerador
municipal imprime o "Código de Tributação" no formato do município
("042201/001" = item 4.22 da LC 116), a alíquota sem "%" ("2,00") e a tinta
dos dígitos do meio do CNPJ do tomador sai clara demais (73.393.696 lido
"73.293 696" / "73.303 698"). Sintomas antes deste módulo: alíquota 0,
item 3115, tomador com CNPJ zerado, prestador sem município/CEP quando o
OCR lê a barra como "I"/"1" ("FORTALEZAICE", "2304400160811-341"), ano da
discriminação corrompido ("9 202€", "11 2028.") e, na nº 12901, o "6" do
BC ISSQN / VALOR LÍQUIDO lido "5" (1.958,00 no lugar de 1.968,00).

Divisão de trabalho:

* `reler_campos(page)` (chamado no `_ocr_page`): relê em recortes ancorados
  nos rótulos da grade — vários zooms, com e sem binarização (a binarização
  em 200 escurece a tinta clara) — o CNPJ e o endereço do tomador e o
  período no fim da "Descrição do Serviço". Só devolve o que for
  confirmado por leituras de ZOOMS DISTINTOS (CNPJ: e ainda o dígito
  verificador) em linhas SINTÉTICAS `DFV2FZ_*`, anexadas ao fim do texto.
* `aplicar(texto)` (chamado no `parse`, antes de qualquer campo): costura as
  releituras confirmadas no lugar dos valores ilegíveis e normaliza os
  rótulos/separadores lidos errado. Nada é preenchido sem leitura.
* `item_lc116`, `aliquota_sem_percentual` e `conciliar_valores`: campos do
  formato municipal e a identidade BC x alíquota = ISSQN como juiz de uma
  divergência entre leituras de valor (nunca preenche um campo vazio).

Tudo gated por `eh_danfse_v2_fortaleza`: nenhuma outra DANFSe v2.0 muda.
"""
import re
from collections import Counter
from typing import Callable, Dict, List, Optional, Tuple

CMUN_FORTALEZA = '2304400'
MARC_TOMADOR_CNPJ = 'DFV2FZ_TOMADOR_CNPJ:'
MARC_TOMADOR_ENDERECO = 'DFV2FZ_TOMADOR_ENDERECO:'
MARC_DESCRICAO_PERIODO = 'DFV2FZ_DESCRICAO_PERIODO:'

_UFS = {'AC', 'AL', 'AM', 'AP', 'BA', 'CE', 'DF', 'ES', 'GO', 'MA', 'MG', 'MS', 'MT', 'PA',
        'PB', 'PE', 'PI', 'PR', 'RJ', 'RN', 'RO', 'RR', 'RS', 'SC', 'SE', 'SP', 'TO'}

# "Código de Tributação" do gerador municipal: "042201/001" (item 04.22,
# subitem 01, desdobro municipal 001). O rótulo nacional da v2.0 é "Código de
# Tributação Nacional/Municipal" com valor "XX.XX.XX" — formato diferente.
_RE_COD_TRIB = re.compile(r'C[óo]digo\s+de\s+Tributa[çc][ãa]o\s*\n+\s*(\d{2})(\d{2})(\d{2})/\d{3}\b',
                          re.IGNORECASE)


def eh_danfse_v2_fortaleza(t: str) -> bool:
    """DANFSe v2.0 + chave de acesso do município de Fortaleza (cMun
    2304400) + o "Código de Tributação" no formato municipal."""
    return bool(t and re.search(r'DANFSe\s*v\s*2', t, re.IGNORECASE)
                and re.search(r'(?<!\d)' + CMUN_FORTALEZA + r'\d{43}(?!\d)', t)
                and _RE_COD_TRIB.search(t))


def cnpj_valido(d: str) -> bool:
    if len(d) != 14 or len(set(d)) == 1:
        return False
    def dv(base, pesos):
        r = sum(int(a) * b for a, b in zip(base, pesos)) % 11
        return '0' if r < 2 else str(11 - r)
    p1 = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
    return dv(d[:12], p1) == d[12] and dv(d[:13], [6] + p1) == d[13]


def _formata_cnpj(d: str) -> str:
    return f'{d[:2]}.{d[2:5]}.{d[5:8]}/{d[8:12]}-{d[12:]}'


# --------------------------------------------------------------------------
# Votação das releituras (sem imagem: testável com as leituras em texto)
# --------------------------------------------------------------------------

def _vence(votos: Dict[str, set], cont: Counter) -> Optional[str]:
    """Candidato com leituras de pelo menos 2 zooms distintos e vantagem
    estrita (em número de leituras) sobre o 2º colocado."""
    if not cont:
        return None
    ordem = cont.most_common(2)
    topo, n = ordem[0]
    segundo = ordem[1][1] if len(ordem) > 1 else 0
    return topo if len(votos[topo]) >= 2 and n > segundo else None


def votar_cnpj(leituras: List[Tuple[int, str]]) -> Optional[str]:
    """Só leituras com 14 dígitos que passam no DV; exige um ÚNICO CNPJ
    válido entre todas elas (dois válidos distintos = dúvida)."""
    votos: Dict[str, set] = {}
    cont: Counter = Counter()
    for zoom, txt in leituras:
        d = re.sub(r'\D', '', txt or '')
        if cnpj_valido(d):
            votos.setdefault(d, set()).add(zoom)
            cont[d] += 1
    if len(cont) != 1:
        return None
    return _vence(votos, cont)


def _normaliza_linha(s: str) -> str:
    s = re.sub(r'\s*,\s*', ', ', (s or '').strip())
    s = re.sub(r'\s+', ' ', s)
    return s.strip(' .|-—_')


def votar_linha(leituras: List[Tuple[int, str]]) -> Optional[str]:
    votos: Dict[str, set] = {}
    cont: Counter = Counter()
    for zoom, txt in leituras:
        linha = _normaliza_linha((txt or '').split('\n')[0])
        if len(linha) >= 5:
            votos.setdefault(linha, set()).add(zoom)
            cont[linha] += 1
    return _vence(votos, cont)


# Último "<mês> <ano>" da linha: o recorte vai até a borda da grade e as
# leituras trazem lixo depois do ponto final ("11 2026. |", "11 2026, cm aaa").
_RE_PERIODO = re.compile(r'(?<!\d)(\d{1,2})\s+(20\d{2})(?!\d)\s*([.,])?')


def votar_periodo(leituras: List[Tuple[int, str]]) -> Optional[str]:
    """Período "<mês> <ano>" no FIM da descrição ("... 9 2026."). Vota o par
    mês/ano; o ponto final vale quando a maioria das leituras vencedoras
    termina em pontuação (o "." impresso sai "," nos zooms baixos)."""
    votos: Dict[str, set] = {}
    cont: Counter = Counter()
    pont: Counter = Counter()
    for zoom, txt in leituras:
        achados = list(_RE_PERIODO.finditer((txt or '').split('\n')[0]))
        m = achados[-1] if achados else None
        if not m or not 1 <= int(m.group(1)) <= 12:
            continue
        k = f'{int(m.group(1))} {m.group(2)}'
        votos.setdefault(k, set()).add(zoom)
        cont[k] += 1
        pont[(k, bool(m.group(3)))] += 1
    k = _vence(votos, cont)
    if not k:
        return None
    return k + ('.' if pont[(k, True)] > pont[(k, False)] else '')


# --------------------------------------------------------------------------
# Releitura por recorte (imagem) — chamada no `_ocr_page`
# --------------------------------------------------------------------------

_ZOOM_PAGINA = 3.0
_ZOOMS = (3, 4, 5, 6, 8)
_LIMIARES = (None, 200)


def reler_campos(page) -> str:
    """Relê, em recortes ancorados nos rótulos (via `image_to_data` da
    página em zoom 3), o CNPJ e o endereço do tomador e o período da
    descrição. Devolve as linhas sintéticas confirmadas ('' se nada)."""
    try:
        import io
        import pymupdf
        import pytesseract
        from PIL import Image

        pix = page.get_pixmap(matrix=pymupdf.Matrix(_ZOOM_PAGINA, _ZOOM_PAGINA))
        img = Image.open(io.BytesIO(pix.tobytes('png')))
        d = pytesseract.image_to_data(img, lang='por', output_type=pytesseract.Output.DICT)
        palavras = []
        for i, txt in enumerate(d['text']):
            if txt.strip():
                palavras.append(dict(t=txt.strip(), x=d['left'][i], y=d['top'][i], h=d['height'][i],
                                     linha=(d['block_num'][i], d['par_num'][i], d['line_num'][i])))
        palavras.sort(key=lambda w: (w['y'], w['x']))

        def _primeira(pred, depois_de=-1):
            return next((w for w in palavras if w['y'] > depois_de and pred(w)), None)

        tomador = _primeira(lambda w: w['t'].upper().startswith('TOMADOR'))
        if not tomador:
            return ''
        # Rótulo "CNPJ/CPF/NIF" do tomador: na MESMA faixa do cabeçalho.
        cnpj_rot = _primeira(lambda w: w['t'].upper().startswith('CNPJ')
                             and abs(w['y'] - tomador['y']) <= 3 * tomador['h'], tomador['y'] - 3 * tomador['h'])
        end_rot = _primeira(lambda w: w['t'].startswith('Endere'), tomador['y'])

        def _linha_de(w):
            # Ordem por X: palavras da mesma linha com 1 px de diferença no Y
            # sairiam fora de ordem na lista ordenada por (y, x).
            return ' '.join(p['t'] for p in sorted((p for p in palavras if p['linha'] == w['linha']),
                                                   key=lambda p: p['x']))

        desc_rot = _primeira(lambda w: w['t'].startswith('Descri')
                             and re.search(r'Descri\S*\s+do\s+Servi', _linha_de(w)))

        def _ler(rotulo, largura):
            x0, y0 = rotulo['x'], rotulo['y'] + rotulo['h']
            rect = pymupdf.Rect((x0 - 6) / _ZOOM_PAGINA, (y0 + 2) / _ZOOM_PAGINA,
                                (x0 + largura) / _ZOOM_PAGINA, (y0 + 40) / _ZOOM_PAGINA)
            leituras = []
            for zoom in _ZOOMS:
                p = page.get_pixmap(matrix=pymupdf.Matrix(zoom, zoom), clip=rect)
                cinza = Image.open(io.BytesIO(p.tobytes('png'))).convert('L')
                for limiar in _LIMIARES:
                    im = cinza if limiar is None else cinza.point(lambda v, lim=limiar: 0 if v < lim else 255)
                    leituras.append((zoom, pytesseract.image_to_string(im, lang='por', config='--psm 7')))
            return leituras

        linhas = []
        if cnpj_rot:
            cnpj = votar_cnpj(_ler(cnpj_rot, 380))
            if cnpj:
                linhas.append(f'{MARC_TOMADOR_CNPJ} {cnpj}')
            if end_rot:
                # Endereço ocupa as 2 primeiras colunas: vai até o início da
                # coluna do E-mail (a do "CNPJ/CPF/NIF" + 1 coluna).
                largura = cnpj_rot['x'] + 380 - end_rot['x']
                end = votar_linha(_ler(end_rot, largura)) if largura > 200 else None
                if end:
                    linhas.append(f'{MARC_TOMADOR_ENDERECO} {end}')
        if desc_rot:
            per = votar_periodo(_ler(desc_rot, img.size[0] - desc_rot['x'] - 90))
            if per:
                linhas.append(f'{MARC_DESCRICAO_PERIODO} {per}')
        return '\n'.join(linhas)
    except Exception:
        return ''


# --------------------------------------------------------------------------
# Texto — chamado no `parse`
# --------------------------------------------------------------------------

def _marcador(t: str, marc: str) -> Optional[str]:
    m = re.search(r'^' + re.escape(marc) + r'[ \t]*(.+?)[ \t]*$', t, re.MULTILINE)
    return m.group(1) if m else None


def aplicar(t: str, prefixos_uf: Optional[Dict[str, str]] = None) -> Tuple[str, List[str]]:
    """Costura as releituras confirmadas e normaliza o que o OCR deste
    gerador lê errado. Devolve (texto, avisos)."""
    avisos: List[str] = []
    m_tom = re.search(r'TOMADOR\s*\W{0,4}\s*ADQUIRENTE', t, re.IGNORECASE)
    m_fim = re.search(r'(?:DESTINAT[ÁA]RIO|INTERMEDI[ÁA]RIO)\s+DA\s+OPERA|SERVI[ÇC]O\s+PRESTADO',
                      t[m_tom.end():], re.IGNORECASE) if m_tom else None
    if m_tom and m_fim:
        ini, fim = m_tom.end(), m_tom.end() + m_fim.start()
        bloco = t[ini:fim]

        cnpj = _marcador(t, MARC_TOMADOR_CNPJ)
        m_doc = re.search(r'(CNPJ\S*[ \t]*\n+[ \t]*)([^\n]*)', bloco, re.IGNORECASE)
        if cnpj and m_doc and not cnpj_valido(re.sub(r'\D', '', m_doc.group(2))):
            avisos.append(f"CNPJ do tomador ilegível na leitura da página ({m_doc.group(2).strip()}); "
                          f"usado {_formata_cnpj(cnpj)}, confirmado por releituras do recorte "
                          "(dígito verificador conferido)")
            bloco = bloco[:m_doc.start(2)] + _formata_cnpj(cnpj) + bloco[m_doc.end(2):]
        elif m_doc and not cnpj_valido(re.sub(r'\D', '', m_doc.group(2))):
            avisos.append(f"CNPJ do tomador ilegível ({m_doc.group(2).strip()}: não passa no dígito "
                          "verificador e as releituras do recorte não o confirmaram) - CNPJ gravado "
                          "zerado; confira o documento do tomador manualmente")

        end = _marcador(t, MARC_TOMADOR_ENDERECO)
        m_end = re.search(r'(Endere[çc]o[ \t]*\n+[ \t]*)([^\n]*)', bloco, re.IGNORECASE)
        if end and m_end and _normaliza_linha(m_end.group(2)) != end:
            avisos.append(f"Endereço do tomador relido no recorte: \"{m_end.group(2).strip()}\" -> \"{end}\"")
            bloco = bloco[:m_end.start(2)] + end + bloco[m_end.end(2):]
        # Tipo de logradouro: o "a" final de "Rua" (tinta clara) sai "s" em
        # quase todas as leituras da nº 19900, inclusive nas releituras.
        # "Rus" não é tipo de logradouro; só a troca s->a da 1ª palavra,
        # seguida de outra palavra capitalizada, e sempre com aviso.
        m_end = re.search(r'(Endere[çc]o[ \t]*\n+[ \t]*)Rus(?=[ \t]+[A-ZÀ-Ú])', bloco)
        if m_end:
            avisos.append("Tipo de logradouro do tomador lido \"Rus\" pelo OCR - gravado \"Rua\"; confira")
            bloco = bloco[:m_end.end(1)] + 'Rua' + bloco[m_end.end():]
        t = t[:ini] + bloco + t[fim:]

    per = _marcador(t, MARC_DESCRICAO_PERIODO)
    m_desc = re.search(r'(Descri[çc][ãa]o\s+do\s+Servi[çc]o[ \t]*\n+[ \t]*)([^\n]*)', t, re.IGNORECASE)
    if per and m_desc:
        mes = per.split()[0]
        linha = m_desc.group(2).rstrip()
        m_fim_l = re.search(r'(?<!\d)' + mes + r'\s+\S+$', linha)
        if m_fim_l and m_fim_l.group(0) != per:
            nova = linha[:m_fim_l.start()] + per
            avisos.append(f"Período da discriminação relido no recorte: \"{m_fim_l.group(0)}\" -> \"{per}\"")
            t = t[:m_desc.start(2)] + nova + t[m_desc.end(2):]

    # Separadores "/" lidos como "I"/"1".
    t = re.sub(r'(OPERA[ÇC][ÃA]O)\s*[I1l!]\s*(SERVI[ÇC]O)', r'\1/\2', t, flags=re.IGNORECASE)
    t = re.sub(r'(C[óo]digo\s+IBGE)I(CEP)', r'\1/\2', t, flags=re.IGNORECASE)
    t = re.sub(r'(?m)^(\d{7})1(\d{5}-\d{3})[ \t]*$', r'\1/\2', t)

    prefixos_uf = prefixos_uf or {}
    ibges = set(re.findall(r'(?<!\d)(\d{7})\s*/\s*\d{5}-?\d{3}', t))

    def _mun(m):
        nome, uf = m.group(2), m.group(3)
        pref = prefixos_uf.get(uf)
        if uf in _UFS and pref and any(c.startswith(pref) for c in ibges):
            return f'{m.group(1)}{nome}/{uf}'
        return m.group(0)
    t = re.sub(r'(?m)^(Munic\w{2,4}\s*/\s*Sigla\s+UF[ \t]*\n+[ \t]*)([A-ZÀ-Ú][A-ZÀ-Ú .\'-]*?)I([A-Z]{2})[ \t]*$',
               _mun, t)

    # E-mail do PRESTADOR com o "." do domínio lido como espaço
    # ("dependenciaQbradescoseguros com.br"). Só antes do bloco do tomador:
    # o e-mail do tomador destas notas sai com a parte local corrompida
    # ("administralivol)adpeb com.br") e não pode virar um e-mail "válido".
    m_tom = re.search(r'TOMADOR\s*\W{0,4}\s*ADQUIRENTE', t, re.IGNORECASE)
    if m_tom:
        t = re.sub(r'(?m)^(E-?\s*mail\W*\n+[ \t]*\S+?)[ \t]+(com|net|org)(\.br)?[ \t]*$', r'\1.\2\3',
                   t[:m_tom.start()]) + t[m_tom.start():]
    return t, avisos


def item_lc116(t: str) -> Optional[str]:
    """"042201/001" -> "0422" (item 4.22 da LC 116, 4 dígitos como as demais
    DANFSe)."""
    m = _RE_COD_TRIB.search(t)
    return m.group(1) + m.group(2) if m else None


def aliquota_sem_percentual(t: str) -> float:
    """"Alíquota Aplicada\\n2,00" (sem "%") -> 2.0 (em %); 0.0 se ausente."""
    m = re.search(r'Al[íi]quota\s+Aplicada[ \t]*\n+[ \t]*(\d{1,2}[.,]\d{1,4})[ \t]*%?[ \t]*\n', t, re.IGNORECASE)
    return float(m.group(1).replace(',', '.')) if m else 0.0


def conciliar_valores(operacao: float, base: float, liquido: float, aliquota: float,
                      iss: float) -> Optional[Tuple[float, List[str]]]:
    """Juiz da divergência entre VALOR DA OPERAÇÃO, BC ISSQN e VALOR LÍQUIDO
    numa nota SEM deduções, descontos nem retenções (o chamador garante),
    onde os três são o mesmo valor impresso: vale o único lido que fecha
    `valor x alíquota = ISSQN Apurado`. Devolve (valor, avisos) ou None
    (sem divergência, ou nenhum/mais de um candidato fecha)."""
    lidos = [v for v in (operacao, base, liquido) if v]
    if not lidos or not aliquota or not iss or len(set(lidos)) == 1:
        return None
    fecham = {v for v in lidos if abs(round(v * aliquota + 1e-9, 2) - iss) <= 0.005}
    if len(fecham) != 1:
        return None
    v = fecham.pop()
    nomes = (('VALOR DA OPERAÇÃO / SERVIÇO', operacao), ('BC ISSQN', base), ('VALOR LÍQUIDO DA NFS-e', liquido))
    lidos_txt = '; '.join(f'{n} lido {x:.2f}' for n, x in nomes if x)
    return v, [f"Valores da nota divergentes na leitura OCR ({lidos_txt}); usado {v:.2f}, o único que "
               f"fecha BC x alíquota ({aliquota * 100:.2f}%) = ISSQN Apurado ({iss:.2f}) - confira"]
