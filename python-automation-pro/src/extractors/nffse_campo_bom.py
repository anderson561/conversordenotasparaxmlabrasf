"""NFFS-e de Campo Bom/RS ("NOTA FISCAL FATURA DE SERVIÇOS ELETRÔNICA -
NFFS-e", Secretaria Municipal de Finanças).

Achado real 2026-12-30: "STAUMMAQ 1.pdf" pág. 10, nota nº 54381847, TICKET
SOLUCOES HDFGT S.A. (03.506.307/0001-57) -> STAUMMAQ, R$ 149,00, ISS 2%
(R$ 2,98) pelo prestador. PDF escaneado (OCR).

A página traz "Número NFS-e Nacional" e "Chave de Acesso NFS-e Nacional", por
isso a detecção a põe em LAYOUT_NACIONAL (DANFSe v1.0) — e o número da nota
sai certo por lá. Mas a grade de valores, a coluna do item da LC 116, o
"Código de Verificação" e a tabela de itens são do template MUNICIPAL, que a
DANFSe v1.0 não conhece: o XML saía com valores zerados, item no default
genérico 03115, a chave nacional como código de verificação e a
discriminação com o cabeçalho da tabela e lixo de OCR.

Funções PURAS sobre texto (testáveis sem PDF), cada campo só aceito quando
confere com a aritmética do próprio documento ou com uma segunda leitura;
o que não confere devolve None e o chamador mantém o comportamento anterior
(princípio de integridade fiscal do projeto). `ler_recortes` faz as
releituras dedicadas (coluna "Descrição" da tabela de itens e a linha do
"Código de Verificação") sobre a imagem da página.
"""
import re
from typing import Dict, List, Optional, Tuple

_MARCA = re.compile(
    r'NOTA\s+FISCAL\s+FATURA\s+DE\s+SERVI[ÇC]OS\s+ELETR[ÔO]NICA\s*[-–—]\s*NFFS-?e', re.IGNORECASE)
_DEMONSTRATIVO = re.compile(r'DEMONSTRATIVO\s+DE\s+C[ÁA]LCULO', re.IGNORECASE)

_NUM = r'(\d{1,3}(?:\.\d{3})*,\d{2})'

# Linha de item: "<L.C. 116> <alíquota %> <unitário> <qtd>/<unid> <desconto>
# <valor serviço> <ISSQN>" (a descrição, à esquerda, quebra em 2 linhas e o
# OCR de página inteira a estropia — ela vem do recorte dedicado).
_LINHA_ITEM = re.compile(
    r'(?<![\d.,])(\d{1,2})\.(\d{2})\s+(\d{1,2},\d{4,8})\s+' + _NUM + r'\s+(\d+,\d{2})\s*/\s*([A-Z]{1,4})\s+'
    + _NUM + r'\s+' + _NUM + r'\s+' + _NUM + r'(?![\d,])')

MARCADOR_DESCRICAO_ILEGIVEL = '[DESCRIÇÃO ILEGÍVEL - CONFERIR NA NOTA]'


def eh_nffse_campo_bom(t: str) -> bool:
    """Template NFFS-e (título próprio + "DEMONSTRATIVO DE CÁLCULO")."""
    return bool(t and _MARCA.search(t) and _DEMONSTRATIVO.search(t))


def _v(s: str) -> float:
    return float(s.replace('.', '').replace(',', '.'))


def _br(x: float) -> str:
    return f'{x:,.2f}'.replace(',', '_').replace('.', ',').replace('_', '.')


def _itens(t: str) -> List[Tuple]:
    """Linhas de item entre "DISCRIMINAÇÃO DOS SERVIÇOS" e "VALOR TOTAL DA
    NOTA FISCAL"; cada uma conferida (qtd x unitário - desconto = valor;
    valor x alíquota = ISSQN, tolerância de arredondamento)."""
    m_ini = re.search(r'DISCRIMINA[ÇC][ÃA]O\s+DOS\s+SERVI[ÇC]OS', t, re.IGNORECASE)
    m_fim = re.search(r'VALOR\s+TOTAL\s+DA\s+NOTA\s+FISCAL', t, re.IGNORECASE)
    if not m_ini or not m_fim or m_fim.start() < m_ini.end():
        return []
    itens = []
    for m in _LINHA_ITEM.finditer(t[m_ini.end():m_fim.start()]):
        grupo, sub = m.group(1), m.group(2)
        aliq = _v(m.group(3))
        unit, qtd, desc = _v(m.group(4)), _v(m.group(5)), _v(m.group(7))
        valor, iss = _v(m.group(8)), _v(m.group(9))
        if not 1 <= int(grupo) <= 40:
            return []
        if abs(round(qtd * unit - desc, 2) - valor) > 0.01 or abs(round(valor * aliq / 100, 2) - iss) > 0.01:
            return []
        itens.append((grupo.zfill(2) + sub, aliq, unit, m.group(5), m.group(6), valor, iss))
    return itens


def valores(t: str) -> Optional[Dict[str, float]]:
    """Valores do "DEMONSTRATIVO DE CÁLCULO", conferidos pela própria nota:
    Valor de Serviço = VALOR TOTAL DA NOTA FISCAL = soma dos itens; Base de
    Cálculo = serviço - não tributáveis - deduções - redução; ISSQN = base x
    alíquota dos itens (única) = soma do ISSQN dos itens. A "Base de Cálculo"
    do bloco IBS/CBS (outro tributo) fica de fora por construção: a âncora é
    a grade do ISSQN. Qualquer divergência -> None."""
    if not eh_nffse_campo_bom(t):
        return None
    m1 = re.search(
        r'Valor\s+de\s+Servi[çc]o\s+Itens\s+N[ãa]o\s+Tribut[áa]veis\s+Desconto\s+Condicional\s+Dedu[çc][õo]es'
        r'[ \t]*\n\s*' + _NUM + r'\s+' + _NUM + r'\s+' + _NUM + r'\s+' + _NUM, t, re.IGNORECASE)
    m2 = re.search(
        r'Redu[çc][ãa]o\s+na\s+Base\s+de\s+C[áa]lculo[^\n]*?Valor\s+Aproximado\s+de\s+Tributos\s+'
        r'Base\s+de\s+C[áa]lculo\s+ISSQN[ \t]*\n\s*' + _NUM + r'\s+' + _NUM + r'\s+' + _NUM + r'\s+' + _NUM,
        t, re.IGNORECASE)
    m_tot = re.search(r'VALOR\s+TOTAL\s+DA\s+NOTA\s+FISCAL\s*:\s*R\$\s*' + _NUM, t, re.IGNORECASE)
    m_liq = re.search(r'VALOR\s+L[ÍI]QUIDO\s+DA\s+NOTA\s+FISCAL\s*:\s*R\$\s*' + _NUM, t, re.IGNORECASE)
    if not (m1 and m2 and m_tot and m_liq):
        return None
    serv, nao_trib, desc_cond, deducoes = (_v(m1.group(i)) for i in range(1, 5))
    reducao, base, iss = _v(m2.group(1)), _v(m2.group(3)), _v(m2.group(4))
    total, liquido = _v(m_tot.group(1)), _v(m_liq.group(1))
    itens = _itens(t)
    aliqs = {it[1] for it in itens}
    if not itens or len(aliqs) != 1 or serv <= 0:
        return None
    aliq = aliqs.pop() / 100
    if abs(serv - total) > 0.005 or abs(sum(it[5] for it in itens) - serv) > 0.005:
        return None
    if abs(round(serv - nao_trib - deducoes - reducao, 2) - base) > 0.005:
        return None
    if abs(round(base * aliq, 2) - iss) > 0.01 or abs(sum(it[6] for it in itens) - iss) > 0.015:
        return None

    def _grade(rotulos: str, n: int) -> Optional[List[float]]:
        m = re.search(rotulos + r'[^\n]*\n\s*' + r'\s+'.join([_NUM] * n), t, re.IGNORECASE)
        return [_v(m.group(i)) for i in range(1, n + 1)] if m else None

    # Retenções federais (PIS/COFINS "Débito Apuração Própria" são débito do
    # próprio prestador, não retenção — mesma decisão da DANFSe Nacional).
    g_irrf = _grade(r'IRRF\s*-\s*Imposto\s+de\s+Renda\s+Retido\s+na\s+Fonte', 3)
    g_inss = _grade(r'Contribui[çc][ãa]o\s+Previdenci[áa]ria\s*-\s*Retida\s+Contribui[çc][õo]es\s+Sociais\s*-\s*Retidas', 2)
    if g_irrf is None or g_inss is None:
        return None
    irrf, inss, contrib = g_irrf[0], g_inss[0], g_inss[1]
    iss_retido = bool(re.search(r'RESPONSABILIDADE\s+PELO\s+ISSQN[^\n]*\n[^\n]*\bTomador\b', t, re.IGNORECASE))
    esperado = serv - desc_cond - irrf - inss - contrib - (iss if iss_retido else 0.0)
    if abs(round(esperado, 2) - liquido) > 0.01:
        return None
    return dict(valor_servicos=serv, valor_deducoes=deducoes, base_calculo=base, aliquota=aliq,
                valor_iss=iss, iss_retido=iss_retido, valor_ir=irrf, valor_inss=inss,
                valor_contribuicoes_sociais_retidas=contrib, desconto_condicionado=desc_cond,
                valor_liquido_nfse=liquido)


def item_lc116(t: str) -> Optional[str]:
    """Item da LC 116 da coluna "L.C. 116" ("10.05" -> "1005"), só quando
    todas as linhas de item (conferidas) trazem o mesmo código."""
    if not eh_nffse_campo_bom(t):
        return None
    codigos = {it[0] for it in _itens(t)}
    return codigos.pop() if len(codigos) == 1 else None


_RE_COD_VERIF = re.compile(r'C[óo]digo\s+de\s+Verifica[çc][ãa]o\s*:\s*([A-Z0-9]{3}\.[A-Z0-9]{3}\.[A-Z0-9]{3})(?![A-Za-z0-9])')


def codigo_verificacao(t: str, leituras_recorte: List[str]) -> Optional[str]:
    """"Código de Verificação: P7A.FDJ.Q3G" do bloco AUTENTICIDADE, como
    impresso (com os pontos). Só aceito quando a leitura de página inteira
    e ao menos uma releitura do recorte da linha concordam."""
    if not eh_nffse_campo_bom(t):
        return None
    m = _RE_COD_VERIF.search(t)
    if not m:
        return None
    for leitura in leituras_recorte or []:
        m_r = _RE_COD_VERIF.search(leitura or '')
        if m_r and m_r.group(1) == m.group(1):
            return m.group(1)
    return None


def _descricoes(leitura: str) -> List[str]:
    """Descrições da coluna "Descrição": cada item começa com "<código> - "
    e a quebra de linha seguinte (sem código) é continuação."""
    descs: List[str] = []
    for linha in (leitura or '').splitlines():
        linha = re.sub(r'\s+', ' ', linha).strip()
        if not linha or re.match(r'^Descri[çc][ãa]o$', linha, re.IGNORECASE):
            continue
        if re.match(r'^\d{3,6}\s*-\s*\S', linha):
            descs.append(re.sub(r'^(\d{3,6})\s*-\s*', r'\1 - ', linha))
        elif descs and re.fullmatch(r"[A-ZÀ-Ú0-9][A-ZÀ-Ú0-9 .,/&'-]*", linha):
            descs[-1] += ' ' + linha
        else:
            return []  # linha que não é nem item nem continuação: leitura não confiável
    return descs


def discriminacao(t: str, leituras_recorte: List[str]) -> Tuple[Optional[str], List[str]]:
    """Discriminação item a item, no formato " | " das tabelas de itens do
    conversor: "<descrição> - <qtd> <unid> x R$ <unitário> = R$ <valor>".
    Descrição só quando duas releituras do recorte da coluna concordam e o
    número de descrições bate com o de linhas de item conferidas; senão
    marcador explícito + aviso (nunca texto inventado). Sem linhas de item
    conferidas (soma = VALOR TOTAL) -> (None, []), comportamento anterior."""
    if not eh_nffse_campo_bom(t):
        return None, []
    itens = _itens(t)
    m_tot = re.search(r'VALOR\s+TOTAL\s+DA\s+NOTA\s+FISCAL\s*:\s*R\$\s*' + _NUM, t, re.IGNORECASE)
    if not itens or not m_tot or abs(sum(it[5] for it in itens) - _v(m_tot.group(1))) > 0.005:
        return None, []
    lidas = [d for d in (_descricoes(l) for l in leituras_recorte or []) if len(d) == len(itens)]
    descs = None
    for i, a in enumerate(lidas):
        if any(a == b for b in lidas[i + 1:]):
            descs = a
            break
    avisos: List[str] = []
    if descs is None:
        descs = [MARCADOR_DESCRICAO_ILEGIVEL] * len(itens)
        avisos.append("Descrição dos itens da NFFS-e não lida com confiança - discriminação com "
                      "marcador; confira a descrição na nota")
    partes = [f"{d} - {it[3]} {it[4]} x R$ {_br(it[2])} = R$ {_br(it[5])}" for d, it in zip(descs, itens)]
    return ' | '.join(partes), avisos


def ler_recortes(pdf_path: str, pagina: int) -> Dict[str, List[str]]:
    """Releituras dedicadas sobre a imagem da página: a coluna "Descrição"
    da tabela de itens (entre o cabeçalho "Descrição" e "VALOR TOTAL DA NOTA
    FISCAL", até a coluna "L.C. 116") em 300 dpi com --psm 6 e --psm 4, e a
    linha do "Código de Verificação". Regiões ancoradas nas palavras achadas
    por `image_to_data` (nunca em coordenadas fixas). Qualquer falha -> {}."""
    try:
        import pymupdf
        import pytesseract
        from PIL import Image
        from ..utils import tesseract_config as _tess_cfg
        _tess_cfg.configurar_pytesseract(pytesseract)
        doc = pymupdf.open(pdf_path)
        try:
            page = doc[pagina]
            pix = page.get_pixmap(dpi=300)
        finally:
            doc.close()
        img = Image.frombytes('RGB', (pix.width, pix.height), pix.samples).convert('L')
        data = pytesseract.image_to_data(img, lang='por', config='--psm 4', output_type=pytesseract.Output.DICT)
    except Exception:
        return {}
    palavras = [(w.strip(), data['left'][i], data['top'][i], data['width'][i], data['height'][i])
                for i, w in enumerate(data['text']) if w and w.strip()]
    out: Dict[str, List[str]] = {}

    def _achar(cond, depois_y=-1):
        for w, x, y, lw, h in palavras:
            if y > depois_y and cond(w):
                return x, y, lw, h
        return None

    disc = _achar(lambda w: re.match(r'DISCRIMINA', w, re.IGNORECASE))
    if disc:
        cab = _achar(lambda w: re.fullmatch(r'Descri[çc][ãa]o', w, re.IGNORECASE), disc[1])
        lc = _achar(lambda w: re.fullmatch(r'L\.?C\.?', w, re.IGNORECASE), disc[1])
        fim = _achar(lambda w: re.fullmatch(r'TOTAL', w, re.IGNORECASE), disc[1])
        if cab and lc and fim and lc[0] > cab[0] and fim[1] > cab[1]:
            caixa = (0, cab[1] - 5, lc[0] - 10, fim[1] - 5)
            rec = img.crop(caixa)
            out['descricoes'] = [pytesseract.image_to_string(rec, lang='por', config=f'--psm {p}')
                                 for p in (6, 4)]
    cod = _achar(lambda w: re.fullmatch(r'Verifica[çc][ãa]o:?', w, re.IGNORECASE))
    if cod:
        x, y, lw, h = cod
        rec = img.crop((max(0, x - 400), max(0, y - h // 2), min(img.width, x + lw + 700), y + h + h // 2))
        out['codigo'] = [pytesseract.image_to_string(rec, lang='por', config=f'--psm {p}') for p in (7, 6)]
    return out
