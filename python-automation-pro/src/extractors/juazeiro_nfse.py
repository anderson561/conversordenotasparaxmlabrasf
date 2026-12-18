"""NFS-e do Município de Juazeiro/BA (plataforma WebISS, `juazeiroba.webiss.com.br`).

Achado real 2026-12-17: `2026.11.30 - NFS 1032 - POLIMIX CONCRETO LTDA.pdf`,
pág. 1 - nota 202610 / 0001032 (número 2026100001032, código de verificação
EC5L-NDKK), POLIMIX CONCRETO LTDA (CNPJ 29.067.113/0359-09, Juazeiro/BA) ->
DELTALINE SERVICOS LTDA (CNPJ 01.813.680/0001-25, Salvador/BA), concretagem
(item 07.02, CNAE 4399199), R$ 9.120,00, ISS 5% = R$ 456,00 não retido.

Template pós-reforma do WebISS: cabeçalho "MUNICÍPIO DE JUAZEIRO / Secretaria
Municipal da Fazenda", caixa "Nota: <ano+mês> / <sequencial> / Código
Verificação" à direita, faixa Emissão / Período de Competência / Município de
Prestação do Serviço / Exigibilidade do ISS, blocos PRESTADOR e TOMADOR DE
SERVIÇOS, SERVIÇO PRESTADO (item LC 116 + CNAE), DESCRIÇÃO DOS SERVIÇOS,
TRIBUTOS FEDERAIS (INSS / IR / PIS Próprio / COFINS Próprio / PIS/COFINS/CSLL
Retido / Outras Retenções) e VALORES em duas linhas: a de cima com o ISS
(Valor dos Serviços ... ISS Retido) e a de baixo com IBS/CBS (B.C. do IBS/CBS
... Valor Líquido, Valor Total).

O PDF traz camada de texto só em CID (fonte sem mapa de caracteres), então a
página chega aqui pelo OCR. Sem este módulo ela casava a DANFSe Nacional (pela
"Chave de Acesso da NFS-e Nacional" impressa) e a grade de valores saía
deslocada: a B.C. do IBS/CBS (8.664,00) virava valor dos serviços e líquido,
o Valor Líquido (9.120,00) virava ISS, alíquota 0, item 03115, CNAE zerado,
município Salvador (fallback) e a chave de acesso no lugar do código de
verificação.

A leitura de página inteira perde a caixa do cabeçalho (sequencial e código
de verificação) e a linha da Exigibilidade. `ler_recortes` faz leituras
dedicadas dessas regiões e localiza, pela posição dos rótulos, a coluna da
Inscrição Municipal; `extrair` é PURA sobre texto (testável sem PDF) e só
aceita o que confere: CNPJ por dígito verificador, número conferido com a
chave de acesso impressa, valores pela aritmética da própria nota. O que não
fecha vira sentinela + aviso.

Regras fiscais: PIS/COFINS "Próprio" NÃO são retenção (a nota diz "Tipo de
Retenção do PIS/COFINS/CSLL: 0 - Não Retidos") - nunca vão para
ValorPis/ValorCofins. "*****" em "ISS Retido" = não retido. A B.C. do IBS/CBS
não tem tag no ABRASF 2.01 e é descartada.
"""

from __future__ import annotations

import re
import unicodedata
from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime
from typing import Callable, Dict, Iterable, List, Optional, Tuple

from ..models.nfse_models import Endereco, Entidade, Valores
from .sp_identificador import cnpj_valido

# Código IBGE de Juazeiro/BA (é o cMun que abre a chave de acesso da nota
# real: "2918407..."). Juazeiro/BA não consta na tabela do IBGEResolver, que
# devolveria o fallback da capital (Salvador) - resolvido aqui, só para este
# layout.
COD_IBGE_JUAZEIRO = '2918407'

SENTINELA_NUMERO = '00000000'
SENTINELA_CODIGO_VERIFICACAO = 'XXXX-XXXX'
SENTINELA_DOC = '00000000000000'

_UFS = {
    'AC', 'AL', 'AP', 'AM', 'BA', 'CE', 'DF', 'ES', 'GO', 'MA', 'MT', 'MS', 'MG',
    'PA', 'PB', 'PR', 'PE', 'PI', 'RJ', 'RN', 'RS', 'RO', 'RR', 'SC', 'SP', 'SE', 'TO',
}

_RE_VALOR = r'\d{1,3}(?:\.\d{3})*,\d{2}'
_RE_CNPJ = r'\d{2}\.?\d{3}\.?\d{3}\s*/\s*\d{4}\s*-?\s*\d{2}'
_RE_CPF = r'\d{3}\.\d{3}\.\d{3}\s*-\s*\d{2}'
_RE_CV = r'[A-Z0-9]{4}-[A-Z0-9]{4}'


@dataclass
class NotaJuazeiro:
    numero: str
    codigo_verificacao: str
    data_emissao: datetime
    data_emissao_fallback: bool
    competencia: datetime
    prestador: Entidade
    tomador: Entidade
    discriminacao: str
    servico_codigo: str
    codigo_cnae: Optional[str]
    valores: Valores
    optante_simples: bool
    incentivador_cultural: bool
    municipio_prestacao: Optional[Tuple[str, str]]  # (nome, UF) impresso
    avisos: List[str] = field(default_factory=list)


# ---------------------------------------------------------------------------
# Detecção
# ---------------------------------------------------------------------------

def eh_template(texto: str) -> bool:
    """Gate ESTREITO: cabeçalho "MUNICÍPIO DE JUAZEIRO" (nunca "Juazeiro do
    Norte") + título "NOTA FISCAL DE SERVIÇOS ELETRÔNICA - NFS-e" + marca da
    prefeitura de Juazeiro/BA (URL do WebISS de Juazeiro OU o endereço da
    Secretaria "Juazeiro - Bahia"). "Juazeiro" solto (endereço de
    prestador/tomador de outra nota) nunca basta."""
    t = texto or ''
    cabecalho = re.search(r'MUNIC[ÍI]PIO\s+DE\s+JUAZEIRO\b(?!\s+DO\s+NORTE)', t, re.IGNORECASE)
    titulo = re.search(r'NOTA\s+FISCAL\s+DE\s+SERVI[ÇC]OS\s+ELETR[ÔO]NICA\s*-\s*NFS-?e', t, re.IGNORECASE)
    marca = re.search(r'juazeiroba\s*\.\s*webiss', t, re.IGNORECASE) \
        or re.search(r'Juazeiro\s*-\s*Bahia', t, re.IGNORECASE)
    return bool(cabecalho and titulo and marca)


# ---------------------------------------------------------------------------
# Recortes dedicados (OCR)
# ---------------------------------------------------------------------------

# Regiões em fração da página (x0, y0, x1, y1), com folga em volta.
_REGIAO_CABECALHO = (0.815, 0.015, 0.975, 0.095)  # Nota / sequencial / Código Verificação
_REGIAO_FAIXA = (0.0, 0.135, 0.74, 0.198)         # Emissão ... Exigibilidade do ISS


def ler_recortes(pdf_path: str, page_idx: int) -> Dict[str, List[str]]:
    """Leituras dedicadas por região. Devolve {} em qualquer falha (sem
    Tesseract, página inexistente...) - `extrair` segue só com o texto de
    página inteira e avisa o que faltar.

    Chaves: 'cabecalho_eng' (o 'eng' lê "EC5L" certo; o 'por' troca 5/S),
    'cabecalho_por', 'faixa', e 'im_prestador'/'im_tomador' (texto lido na
    coluna "Inscrição Municipal", na linha do CNPJ do bloco; '' = coluna
    lida e vazia; chave ausente = coluna não localizada)."""
    try:
        import io
        import pymupdf
        import pytesseract
        from PIL import Image

        from ..utils.tesseract_config import configurar_pytesseract
        configurar_pytesseract(pytesseract)

        doc = pymupdf.open(pdf_path)
        try:
            if page_idx < 0 or page_idx >= len(doc):
                return {}
            page = doc.load_page(page_idx)
            imagens = {}
            for z in (3, 4):
                pix = page.get_pixmap(matrix=pymupdf.Matrix(z, z))
                imagens[z] = Image.open(io.BytesIO(pix.tobytes('png'))).convert('L')
        finally:
            doc.close()

        def _crop(im, reg):
            w, h = im.size
            return im.crop((int(reg[0] * w), int(reg[1] * h), int(reg[2] * w), int(reg[3] * h)))

        out: Dict[str, List[str]] = {'cabecalho_eng': [], 'cabecalho_por': [], 'faixa': []}
        for z, im in imagens.items():
            cab = _crop(im, _REGIAO_CABECALHO)
            out['cabecalho_eng'].append(pytesseract.image_to_string(cab, lang='eng', config='--psm 6'))
            out['cabecalho_por'].append(pytesseract.image_to_string(cab, lang='por', config='--psm 6'))
            out['faixa'].append(pytesseract.image_to_string(_crop(im, _REGIAO_FAIXA), lang='por', config='--psm 6'))

        dados = pytesseract.image_to_data(imagens[3], lang='por', output_type=pytesseract.Output.DICT)
        palavras = [((dados['text'][i] or '').strip(), dados['left'][i], dados['top'][i], dados['height'][i])
                    for i in range(len(dados['text'])) if (dados['text'][i] or '').strip()]
        out.update(_inscricoes_municipais(palavras))
        return out
    except Exception:  # noqa: BLE001 - recorte é só reforço; falha = sem recorte
        return {}


def _inscricoes_municipais(palavras) -> Dict[str, List[str]]:
    """Valor da coluna "Inscrição Municipal" na linha do CNPJ de cada bloco,
    delimitada pela posição dos rótulos "Inscrição Muni..." e "Inscrição
    Estadual" (assim um número da IE nunca é tomado pela IM)."""
    def _topo(padrao):
        return next((t for (w, l, t, h) in palavras if re.match(padrao, w, re.IGNORECASE)), None)

    topo_prest = _topo(r'^PRESTADOR$')
    topo_tom = _topo(r'^TOMADOR$')
    topo_serv = next((t for (w, l, t, h) in palavras
                      if re.match(r'^SERVI[ÇC]O$', w, re.IGNORECASE) and topo_tom is not None and t > topo_tom), None)
    out: Dict[str, List[str]] = {}
    for chave, ini, fim in (('im_prestador', topo_prest, topo_tom), ('im_tomador', topo_tom, topo_serv)):
        if ini is None or fim is None:
            continue
        bloco = [p for p in palavras if ini < p[2] < fim]
        x_im = x_ie = top_rot = None
        for i, (w, l, t, h) in enumerate(bloco[:-1]):
            prox = bloco[i + 1][0]
            if re.match(r'^Inscri', w, re.IGNORECASE) and re.match(r'^Muni', prox, re.IGNORECASE):
                x_im, top_rot = l, t
            elif re.match(r'^Inscri', w, re.IGNORECASE) and re.match(r'^Estadual', prox, re.IGNORECASE):
                x_ie = l
        linha_cnpj = next(((t, h) for (w, l, t, h) in bloco
                           if re.fullmatch(_RE_CNPJ + '|' + _RE_CPF, w) and (top_rot is None or t > top_rot)), None)
        if x_im is None or x_ie is None or x_ie <= x_im or linha_cnpj is None:
            continue
        t0, h0 = linha_cnpj
        valor = ' '.join(w for (w, l, t, h) in bloco
                         if abs(t - t0) <= max(h0, h) and x_im - 15 <= l < x_ie - 15)
        out[chave] = [valor]
    return out


# ---------------------------------------------------------------------------
# Helpers de texto
# ---------------------------------------------------------------------------

def _valor(s: str) -> float:
    return float(s.replace('.', '').replace(',', '.'))


def _fmt(v: float) -> str:
    return f"{v:,.2f}".replace(',', '#').replace('.', ',').replace('#', '.')


def _linhas(t: str) -> List[str]:
    return [ln.strip() for ln in (t or '').splitlines()]


def _linha_apos(t: str, rotulo: str) -> Optional[str]:
    """Primeira linha não vazia depois da linha que casa `rotulo`."""
    lns = _linhas(t)
    for i, ln in enumerate(lns):
        if re.search(rotulo, ln, re.IGNORECASE):
            for prox in lns[i + 1:]:
                if prox:
                    return prox
            return None
    return None


def _votar(candidatos: Iterable[str]) -> Tuple[Optional[str], int, int]:
    """(mais votado, votos dele, nº de valores distintos)."""
    c = Counter(x for x in candidatos if x)
    if not c:
        return None, 0, 0
    valor, votos = c.most_common(1)[0]
    return valor, votos, len(c)


def _sem_acento(s: str) -> str:
    return ''.join(ch for ch in unicodedata.normalize('NFKD', s or '') if not unicodedata.combining(ch)).lower().strip()


def _bloco(t: str, inicio: str, fim: str) -> str:
    mi = re.search(inicio, t, re.IGNORECASE)
    if not mi:
        return ''
    mf = re.search(fim, t[mi.end():], re.IGNORECASE)
    return t[mi.end(): mi.end() + mf.start()] if mf else t[mi.end():]


# ---------------------------------------------------------------------------
# Extração
# ---------------------------------------------------------------------------

def extrair(texto: str, recortes: Optional[Dict[str, List[str]]] = None,
            resolver_ibge: Optional[Callable[[str, str], str]] = None) -> NotaJuazeiro:
    """Campos da NFS-e a partir do texto de página inteira (`texto`) e das
    leituras dedicadas (`recortes`, ver `ler_recortes`).
    `resolver_ibge(municipio, uf) -> código IBGE` (Juazeiro/BA é resolvido
    aqui mesmo, ver COD_IBGE_JUAZEIRO)."""
    t = texto or ''
    rec = recortes or {}
    avisos: List[str] = []
    base_resolver = resolver_ibge or (lambda nome, uf: COD_IBGE_JUAZEIRO)

    def resolver(nome: str, uf: str) -> str:
        if _sem_acento(nome) == 'juazeiro' and (uf or '').upper() == 'BA':
            return COD_IBGE_JUAZEIRO
        return base_resolver(nome, uf)

    prestador, optante, incentivador = _prestador(t, rec, resolver, avisos)
    tomador = _tomador(t, rec, resolver, avisos)
    numero = _numero(t, rec, prestador.cnpj_cpf, avisos)
    cv = _codigo_verificacao(rec, avisos)
    data_emissao, competencia, mun_prest, emissao_fallback = _faixa(t, rec, avisos)
    servico_codigo, cnae = _servico(t, avisos)
    discriminacao = _discriminacao(t, avisos)
    valores = _valores(t, avisos)

    return NotaJuazeiro(
        numero=numero, codigo_verificacao=cv, data_emissao=data_emissao,
        data_emissao_fallback=emissao_fallback, competencia=competencia,
        prestador=prestador, tomador=tomador, discriminacao=discriminacao,
        servico_codigo=servico_codigo, codigo_cnae=cnae, valores=valores,
        optante_simples=optante, incentivador_cultural=incentivador,
        municipio_prestacao=mun_prest, avisos=avisos)


def _endereco(linha: Optional[str]) -> Optional[Tuple[str, str, Optional[str], str, str, str, str]]:
    """"Travessa A, 29, Distrito Industrial - CEP: 48909-757 - Juazeiro - BA"
    / "Rua Camboriú, 39 - IAPI - CEP: 40330-533 - Salvador - BA" ->
    (logradouro, número, complemento, bairro, cep, município, UF). O último
    trecho antes do CEP é o bairro; o que houver entre número e bairro é
    complemento."""
    if not linha:
        return None
    m = re.match(r'^(.+?)\s*-\s*CEP\s*:?\s*(\d{2}\.?\d{3})\s*-?\s*(\d{3})\s*-\s*(.+?)\s*-\s*([A-Z]{2})\s*$', linha.strip())
    if not m or m.group(5) not in _UFS:
        return None
    antes_cep, cep = m.group(1), re.sub(r'\D', '', m.group(2)) + m.group(3)
    municipio, uf = m.group(4).strip(), m.group(5)
    mn = re.match(r'^(.+?),\s*(\d+[A-Za-z]?|S/?N)\b\s*(.*)$', antes_cep, re.IGNORECASE)
    if not mn:
        return antes_cep.strip(), 'S/N', None, 'Não informado', cep, municipio, uf
    logradouro, numero = mn.group(1).strip(), mn.group(2).upper()
    partes = [p.strip(' -,') for p in re.split(r'\s*,\s*|\s+-\s+', mn.group(3)) if p.strip(' -,')]
    bairro = partes[-1] if partes else 'Não informado'
    complemento = ' - '.join(partes[:-1]) or None
    return logradouro, numero, complemento, bairro, cep, municipio, uf


def _doc_valido(linha: str) -> Optional[str]:
    for m in re.finditer(_RE_CNPJ, linha or ''):
        d = re.sub(r'\D', '', m.group(0))
        if cnpj_valido(d):
            return d
    return None


def _telefone(linha: str) -> Optional[str]:
    m = re.search(r'\(\s*(\d{2})\s*\)\s*(\d{4,5})\s*-\s*(\d{4})', linha or '')
    return f"({m.group(1)}) {m.group(2)}-{m.group(3)}" if m else None


def _inscricao_municipal(rec, chave: str, papel: str, avisos) -> Optional[str]:
    leituras = rec.get(chave)
    if leituras is None:
        avisos.append(f"Inscrição Municipal do {papel} não localizada na imagem - não informada, conferir na nota")
        return None
    valores = [re.sub(r'\D', '', v) for v in leituras]
    if all(not v for v in valores):
        return None  # coluna lida e vazia na nota
    im, _, distintos = _votar(valores)
    if distintos > 1 or any(re.sub(r'[\d\s]', '', v) for v in leituras):
        avisos.append(f"Inscrição Municipal do {papel} com leitura incerta ({', '.join(leituras)}) - "
                      "não informada, conferir na nota")
        return None
    return im


def _prestador(t: str, rec, resolver, avisos) -> Tuple[Entidade, bool, bool]:
    bloco = _bloco(t, r'PRESTADOR\s+DE\s+SERVI[ÇC]OS', r'TOMADOR\s+DE\s+SERVI[ÇC]OS')
    razao = _linha_apos(bloco, r'^Raz[ãa]o\s+Social\s*$')
    if not razao:
        razao = 'Prestador Não Identificado'
        avisos.append("Razão social do prestador não lida - conferir na nota")

    optante = incentivador = False
    linha_flags = _linha_apos(bloco, r'Incentivador\s+Cultural.*Simples\s+Nacional')
    m = re.search(r'\b(Sim|N[ãa]o)\s+(Sim|N[ãa]o)\s*$', linha_flags or '', re.IGNORECASE)
    if m:
        incentivador = m.group(1).lower() == 'sim'
        optante = m.group(2).lower() == 'sim'
    else:
        avisos.append("Opção pelo Simples Nacional do prestador não lida - tratado como não optante, conferir na nota")

    linha_doc = _linha_apos(bloco, r'^CPF\s*/\s*CNPJ\b')
    cnpj = _doc_valido(linha_doc)
    if not cnpj:
        cnpj = SENTINELA_DOC
        avisos.append("CNPJ do prestador ilegível (nenhuma leitura com dígito verificador válido) - conferir na nota")
    im = _inscricao_municipal(rec, 'im_prestador', 'prestador', avisos)

    end = _endereco(_linha_apos(bloco, r'^Endere[çc]o\s*$'))
    if end:
        logradouro, numero, complemento, bairro, cep, municipio, uf = end
    else:
        logradouro, numero, complemento, bairro, cep = 'Não informado', 'S/N', None, 'Não informado', '00000000'
        municipio, uf = 'Juazeiro', 'BA'
        avisos.append("Endereço do prestador não lido - município assumido Juazeiro/BA (emissor da nota), conferir na nota")
    ent = Entidade(
        cnpj_cpf=cnpj, inscricao_municipal=im, razao_social=razao,
        endereco=Endereco(logradouro=logradouro, numero=numero, complemento=complemento,
                          bairro=bairro, codigo_municipio=resolver(municipio, uf),
                          municipio=municipio, uf=uf, cep=cep),
        telefone=_telefone(linha_doc))
    return ent, optante, incentivador


def _tomador(t: str, rec, resolver, avisos) -> Entidade:
    bloco = _bloco(t, r'TOMADOR\s+DE\s+SERVI[ÇC]OS', r'SERVI[ÇC]O\s+PRESTADO')
    razao = _linha_apos(bloco, r'^Nome\s*/\s*Raz[ãa]o\s+Social\s*$')
    if not razao:
        razao = 'Tomador Não Identificado'
        avisos.append("Razão social do tomador não lida - conferir na nota")
    # Rótulos do tomador podem sair embaralhados no OCR: o documento é a 1ª
    # leitura com dígito verificador válido do bloco.
    doc, linha_doc = None, ''
    for ln in _linhas(bloco):
        doc = _doc_valido(ln)
        if doc:
            linha_doc = ln
            break
    if not doc:
        m = re.search(_RE_CPF, bloco)
        doc = re.sub(r'\D', '', m.group(0)) if m else None
        linha_doc = m.group(0) if m else ''
    if not doc:
        doc = SENTINELA_DOC
        avisos.append("CNPJ/CPF do tomador ilegível (nenhuma leitura com dígito verificador válido) - conferir na nota")
    im = _inscricao_municipal(rec, 'im_tomador', 'tomador', avisos)
    end = _endereco(_linha_apos(bloco, r'^Endere[çc]o\s*$'))
    if end:
        logradouro, numero, complemento, bairro, cep, municipio, uf = end
        codigo = resolver(municipio, uf)
    else:
        logradouro, numero, complemento, bairro, cep = 'Não informado', 'S/N', None, 'Não informado', '00000000'
        municipio, uf, codigo = 'Não informado', 'BA', resolver('Não informado', 'BA')
        avisos.append("Endereço/município do tomador não lidos - conferir na nota")
    return Entidade(
        cnpj_cpf=doc, inscricao_municipal=im, razao_social=razao,
        endereco=Endereco(logradouro=logradouro, numero=numero, complemento=complemento,
                          bairro=bairro, codigo_municipio=codigo, municipio=municipio,
                          uf=uf, cep=cep),
        telefone=_telefone(linha_doc))


def _chave_acesso(t: str) -> Optional[str]:
    m = re.search(r'Chave\s+de\s+Acesso[^:\n]*:\s*([\d\s]{50,70})', t, re.IGNORECASE)
    if not m:
        return None
    d = re.sub(r'\D', '', m.group(1))
    return d[:50] if len(d) >= 50 else None


def _numero(t: str, rec, cnpj_prestador: str, avisos) -> str:
    """Número = "Nota: <ano+mês>" + sequencial (caixa do cabeçalho),
    conferido com o nNFSe da chave de acesso impressa (cMun 7 + ambiente 1 +
    tipo de inscrição 1 + CNPJ 14 + nNFSe 13 + ...), cuja inscrição tem de
    ser o CNPJ do prestador."""
    lidos = []
    for f in rec.get('cabecalho_eng', []) + rec.get('cabecalho_por', []):
        m = re.search(r'Nota\s*:?\s*(\d{6})\W*\n\W*(\d{7})\b', f, re.IGNORECASE)
        if m:
            lidos.append(m.group(1) + m.group(2))
    numero, _, distintos = _votar(lidos)
    if distintos > 1:
        avisos.append(f"Leituras divergentes do número da nota ({', '.join(sorted(set(lidos)))}) - "
                      "usada a mais votada, conferir na nota")

    chave = _chave_acesso(t)
    da_chave = None
    if chave and chave[9:23] == cnpj_prestador:
        da_chave = chave[23:36]
    prefixo = re.search(r'Nota\s*:\s*(\d{6})\b', t)
    if numero and da_chave and numero != da_chave:
        avisos.append(f"Número da nota no cabeçalho ({numero}) diverge do número na chave de acesso "
                      f"({da_chave}) - usado o do cabeçalho, conferir na nota")
    if not numero and da_chave and (not prefixo or da_chave.startswith(prefixo.group(1))):
        numero = da_chave
    if not numero:
        avisos.append("Número da nota ilegível (cabeçalho e chave de acesso) - conferir na nota")
        return SENTINELA_NUMERO
    return numero


def _codigo_verificacao(rec, avisos) -> str:
    """Só leituras 'eng' do cabeçalho (o 'por' troca o "5" por "S"), e só
    quando todas concordam."""
    lidos = []
    for f in rec.get('cabecalho_eng', []):
        m = re.search(r'digo\s+Verifica\w*\s*\n\s*(' + _RE_CV + r')\b', f, re.IGNORECASE)
        lidos.append(m.group(1).upper() if m else None)
    validos = [x for x in lidos if x]
    cv, _, distintos = _votar(validos)
    if cv and distintos == 1:
        return cv
    if validos:
        avisos.append(f"Leituras divergentes do Código de Verificação ({', '.join(sorted(set(validos)))}) - "
                      "não informado, conferir na nota")
    else:
        avisos.append("Código de Verificação ilegível - conferir na nota")
    return SENTINELA_CODIGO_VERIFICACAO


def _faixa(t: str, rec, avisos) -> Tuple[datetime, datetime, Optional[Tuple[str, str]], bool]:
    """Emissão (data e hora), competência (MM/AAAA), município de prestação
    e exigibilidade - linha de valores abaixo dos rótulos da faixa."""
    linhas, exigiveis = [], []
    for f in rec.get('faixa', []) + [t]:
        m = re.search(r'(\d{2}/\d{2}/\d{4})\s+(\d{2}:\d{2}:\d{2})\s+(\d{2}/\d{4})(?:\s+([^\n]+?)\s*-\s*([A-Z]{2})\b)?', f)
        if m:
            linhas.append(m.groups())
        exigiveis.append(bool(re.search(r'\bExig[íi]vel\b', f, re.IGNORECASE)))
    emissoes = [g[0] + ' ' + g[1] for g in linhas]
    comps = [g[2] for g in linhas]
    municipios = [f"{g[3].strip()}|{g[4]}" for g in linhas if g[3] and g[4] in _UFS]
    emissao, _, dist_e = _votar(emissoes)
    comp, _, dist_c = _votar(comps)
    mun, _, dist_m = _votar(municipios)
    if dist_e > 1 or dist_c > 1:
        avisos.append("Leituras divergentes de Emissão/Competência - usada a mais votada, conferir na nota")
    fallback = False
    try:
        data_emissao = datetime.strptime(emissao, '%d/%m/%Y %H:%M:%S') if emissao else None
    except ValueError:
        data_emissao = None
    if data_emissao is None:
        avisos.append("Data de emissão não encontrada (usando a data atual como fallback)")
        data_emissao, fallback = datetime.now(), True
    competencia = None
    if comp:
        mes, ano = int(comp[:2]), int(comp[3:])
        if 1 <= mes <= 12:
            competencia = datetime(ano, mes, 1)
    if competencia is None:
        competencia = datetime(data_emissao.year, data_emissao.month, 1)
        avisos.append("Período de Competência não lido - usado o mês da emissão, conferir na nota")
    if not any(exigiveis):
        avisos.append("Exigibilidade do ISS diferente de \"Exigível\" (ou ilegível) - XML sai como "
                      "exigível, conferir na nota")
    municipio = tuple(mun.split('|')) if mun and dist_m == 1 else None
    return data_emissao, competencia, municipio, fallback


def _servico(t: str, avisos) -> Tuple[str, Optional[str]]:
    bloco = _bloco(t, r'SERVI[ÇC]O\s+PRESTADO', r'DESCRI[ÇC][ÃA]O\s+DOS\s+SERVI[ÇC]OS')
    codigo = '0000'
    m = re.search(r'^\s*(\d{2})\.?(\d{2})\s*-\s', bloco, re.MULTILINE)
    if m:
        codigo = m.group(1) + m.group(2)
    else:
        avisos.append("Código do serviço (item LC 116) não lido - mantido \"0000\", classificar o serviço manualmente")
    m = re.search(r'CNAE\s*:?\s*(\d{4})\s*-?\s*(\d)\s*/?\s*(\d{2})\b', bloco)
    cnae = ''.join(m.groups()) if m else None
    return codigo, cnae


def _discriminacao(t: str, avisos) -> str:
    m = re.search(r'DESCRI[ÇC][ÃA]O\s+DOS\s+SERVI[ÇC]OS\s*\n([\s\S]*?)\n\s*TRIBUTOS\s+FEDERAIS', t, re.IGNORECASE)
    texto = re.sub(r'\s+', ' ', m.group(1)).strip() if m else ''
    if not texto:
        avisos.append("Descrição dos serviços não lida - conferir na nota")
        return 'Serviços prestados conforme nota fiscal.'
    return texto


def _linha_valores(t: str, rotulo: str) -> Optional[str]:
    linha = _linha_apos(t, rotulo)
    if linha is None:
        return None
    # OCR às vezes abre um espaço no separador de milhar ("9. 120,00").
    return re.sub(r'(\d)\.\s+(\d{3},\d{2})', r'\1.\2', linha)


def _valores(t: str, avisos) -> Valores:
    # TRIBUTOS FEDERAIS: INSS, IR, PIS Próprio, COFINS Próprio,
    # PIS/COFINS/CSLL Retido, Outras Retenções.
    inss = ir = pcc_retido = outras = 0.0
    linha = _linha_valores(t, r'INSS\s*\(R\$\).*Outras\s+Reten')
    fed = re.findall(_RE_VALOR, linha or '')
    if len(fed) == 6:
        inss, ir, pcc_retido, outras = _valor(fed[0]), _valor(fed[1]), _valor(fed[4]), _valor(fed[5])
    else:
        avisos.append("Grade de TRIBUTOS FEDERAIS ilegível - retenções federais zeradas, conferir na nota")

    servicos = deducoes = desc_cond = desc_incond = base = aliq = iss = None
    iss_retido, valor_iss_retido = False, 0.0
    linha = _linha_valores(t, r'Valor\s+dos\s+Servi[çc]os\s*\(R\$\).*ISS\s+Retido')
    m = re.match(r'^\s*(' + _RE_VALOR + r')\s+(' + _RE_VALOR + r')\s+(' + _RE_VALOR + r')\s+(' + _RE_VALOR + r')\s+('
                 + _RE_VALOR + r')\s+(\d{1,2},\d{2,4})\s+(' + _RE_VALOR + r')\s*(.*)$', linha or '')
    if m:
        servicos, deducoes, desc_cond, desc_incond, base = (_valor(m.group(i)) for i in range(1, 6))
        aliq, iss = _valor(m.group(6)) / 100.0, _valor(m.group(7))
        resto = m.group(8)
        # "*****" = ISS não retido. Valor monetário = ISS retido.
        mr = re.search(_RE_VALOR, resto)
        if mr:
            valor_iss_retido = _valor(mr.group(0))
            iss_retido = valor_iss_retido > 0
        elif re.search(r'\d', resto):
            avisos.append(f"Campo \"ISS Retido\" com leitura incerta ({resto.strip()}) - tratado como não "
                          "retido, conferir na nota")
    else:
        avisos.append("Linha de VALORES do ISS ilegível - valores zerados, conferir na nota")

    liquido = total = None
    linha = _linha_valores(t, r'B\.?\s*C\.?\s+do\s+IBS.*Valor\s+L[íi]quido.*Valor\s+Total')
    if linha:
        # Alíquota e redução IBS/CBS saem em pares "x,xx/y,yy" - fora.
        sem_pares = re.sub(r'\d+,\d+\s*/\s*\d+,\d+', ' ', linha)
        vs = re.findall(_RE_VALOR, sem_pares)
        if len(vs) >= 2:
            liquido, total = _valor(vs[-2]), _valor(vs[-1])

    if servicos is None:
        servicos = total if total is not None else 0.0
        deducoes = desc_cond = desc_incond = 0.0
        base = 0.0
        aliq = 0.0
        iss = 0.0
        if total is not None:
            avisos.append("Valor dos Serviços lido do \"Valor Total\" - base/alíquota/ISS não lidos, conferir na nota")
    if total is not None and abs(total - servicos) > 0.005:
        avisos.append(f"Valor Total (R$ {_fmt(total)}) diverge do Valor dos Serviços (R$ {_fmt(servicos)}) - "
                      "usado o Valor dos Serviços, conferir na nota")
    if aliq > 0.05 + 1e-9:
        avisos.append(f"Alíquota lida {aliq * 100:.2f}% ".replace('.', ',') + "acima do teto legal de 5% "
                      "(LC 116/2003 art. 8º) — erro de leitura, zerada, conferir na nota")
        aliq = 0.0
    elif aliq and abs(round(base * aliq, 2) - iss) > 0.011:
        avisos.append(f"Base de Cálculo × Alíquota não confere com o ISS lido "
                      f"({base:.2f} × {aliq * 100:.2f}% ≠ {iss:.2f}) — valores mantidos como lidos, conferir na nota")
    if servicos and abs((servicos - deducoes - desc_incond) - base) > 0.005:
        avisos.append(f"B.C. do ISS (R$ {_fmt(base)}) ≠ valor dos serviços − deduções − desconto "
                      f"incondicionado (R$ {_fmt(servicos - deducoes - desc_incond)}) - conferir na nota")

    retencoes = inss + ir + pcc_retido + outras + valor_iss_retido
    calculado = round(servicos - retencoes - desc_incond - desc_cond, 2)
    if liquido is None:
        liquido = max(calculado, 0.0)
        if servicos:
            avisos.append("Valor Líquido não lido - calculado (serviços − retenções − descontos), conferir na nota")
    elif abs(liquido - calculado) > 0.011:
        avisos.append(f"Valor Líquido impresso (R$ {_fmt(liquido)}) ≠ serviços − retenções − descontos "
                      f"(R$ {_fmt(calculado)}) - mantido o impresso, conferir na nota")

    return Valores(
        valor_servicos=servicos, valor_deducoes=deducoes, valor_inss=inss, valor_ir=ir,
        valor_contribuicoes_sociais_retidas=pcc_retido, outras_retencoes=outras,
        iss_retido=iss_retido, valor_iss=iss, valor_iss_retido=valor_iss_retido,
        base_calculo=base, aliquota=aliq, valor_liquido_nfse=liquido,
        desconto_incondicionado=desc_incond, desconto_condicionado=desc_cond)
