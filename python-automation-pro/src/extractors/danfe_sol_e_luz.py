"""DANFE (NF-e Modelo 55) ESCANEADO da SOL E LUZ COMERCIO E SERVICOS EIRELI
(CNPJ 17.974.034/0001-80, Salvador/BA) - leitura por ROTULO do texto de OCR.

Achado real 2026-12-23, NF-e nº 2.423, serie 1 (lote "Notas_Fiscais_emitidas_e_
recebidas_11.2026_-_PH_Gestao_SEDE.pdf", pagina 11 - remessa em comodato de 3
toners para a PH GESTAO E CONSULTORIA SA, R$206,76): a pagina era detectada
como LAYOUT_DANFE_PRODUTO (via OCR), mas `_parse_danfe_produto_ocr` foi escrito
para o texto da nota nº 764 (rotulo e valor FUNDIDOS na mesma linha) e este
DANFE sai do OCR no formato "rotulo\\nvalor" de caixa em caixa. Quase todo
campo caia no sentinela: emitente "Nao Identificado", destinatario com CNPJ
zerado, natureza "VENDA DE MERCADORIA", item "Produto" com NCM/CFOP 0 e vNF 0.

O caminho so e usado quando a chave de acesso (conferida no mod-11) traz este
CNPJ de emitente nas posicoes 6:20 - gate restrito, mesmo racional de
`_CNPJ_SETE_CONNECT`: nenhuma outra nota muda.

Regras de confiabilidade (sentinela + aviso em vez de valor plausivel):
- endereco do destinatario: a pagina inteira funde a caixa ENDERECO com a
  BAIRRO/DISTRITO ("...S PREMIUSGUARAJUBA MONTE GORDO"); as duas caixas sao
  relidas isoladas (`_ocr_recut_danfe_sol_e_luz`) e so aceitas se, juntas,
  reconstroem exatamente a linha fundida;
- linha do item: impressa em fonte miuda, o OCR varia de leitura para leitura.
  A linha e relida em varias escalas/idiomas e cada campo so e aceito por
  MAIORIA (>= 3 leituras iguais e sem empate); a descricao nao atinge maioria
  em nenhuma leitura e fica no sentinela com aviso;
- grade "CALCULO DO IMPOSTO": so aceita quando a identidade contabil fecha.

Funcoes PURAS sobre texto (o recorte de imagem fica em `pdf_extractor`)."""

from __future__ import annotations

import re
from collections import Counter
from typing import Dict, List, Optional, Tuple

CNPJ_EMITENTE = '17974034000180'
MARCADOR = '<<<DANFE_SOL_E_LUZ_RECUT>>>'
_SEP_ENDERECO = '<<<SOL_E_LUZ_ENDERECO>>>'
_SEP_BAIRRO = '<<<SOL_E_LUZ_BAIRRO>>>'
_SEP_ITEM = '<<<SOL_E_LUZ_ITEM>>>'

_MONEY = r'\d{1,3}(?:\.\d{3})*,\d{2}'
_VOTOS_MINIMOS = 3


def eh_emitente(chave_acesso: str) -> bool:
    return len(chave_acesso or '') == 44 and chave_acesso[6:20] == CNPJ_EMITENTE


def serializar_recorte(endereco: str, bairro: str, leituras_item: List[str]) -> str:
    partes = [MARCADOR, _SEP_ENDERECO, (endereco or '').strip(), _SEP_BAIRRO, (bairro or '').strip()]
    for leitura in leituras_item:
        partes += [_SEP_ITEM, (leitura or '').strip()]
    return '\n'.join(partes)


def separar_recorte(texto: str) -> Tuple[str, str, str, List[str]]:
    """texto -> (texto_sem_recorte, endereco, bairro, leituras_item)."""
    base, _, recorte = (texto or '').partition(MARCADOR)
    if not recorte:
        return base, '', '', []
    m_end = re.search(re.escape(_SEP_ENDERECO) + r'\n(.*?)\n' + re.escape(_SEP_BAIRRO), recorte, re.DOTALL)
    m_bai = re.search(re.escape(_SEP_BAIRRO) + r'\n(.*?)(?:\n' + re.escape(_SEP_ITEM) + r'|\Z)', recorte, re.DOTALL)
    leituras = [p.strip() for p in recorte.split(_SEP_ITEM)[1:]]
    return (base, m_end.group(1).strip() if m_end else '', m_bai.group(1).strip() if m_bai else '', leituras)


def _num(s: str) -> float:
    return float(s.replace('.', '').replace(',', '.'))


def _proxima_linha(t: str, rotulo: str) -> Optional[str]:
    """1a linha nao vazia depois da linha que CONTEM `rotulo`."""
    m = re.search(r'(?im)^[^\n]*' + rotulo + r'[^\n]*\n\s*([^\n]+)', t or '')
    return m.group(1).strip() if m else None


def _maioria(valores: List[Optional[str]]) -> Optional[str]:
    """Valor com >= 3 votos e estritamente mais votos que o 2o colocado."""
    cont = Counter(v for v in valores if v)
    if not cont:
        return None
    (v1, n1), *resto = cont.most_common()
    if n1 >= _VOTOS_MINIMOS and (not resto or resto[0][1] < n1):
        return v1
    return None


# --- emitente ---------------------------------------------------------------

def emitente(t: str, letterhead: str) -> Dict[str, Optional[str]]:
    """Razao social pelo canhoto; endereco pelas linhas do letterhead na
    leitura de pagina inteira (antes da caixa "DANFE"); IE pelo recorte do
    letterhead ("INSCRICAO ESTADUAL" seguido do numero)."""
    d: Dict[str, Optional[str]] = dict.fromkeys(
        ('razao_social', 'logradouro', 'numero', 'complemento', 'bairro', 'municipio', 'uf', 'cep',
         'telefone', 'inscricao_estadual'))
    m = re.search(r'RECEBEMOS\s+DE\s+(.+?)\s*OS\s+PRODUTOS', t or '', re.IGNORECASE)
    if m:
        d['razao_social'] = re.sub(r'\s+', ' ', m.group(1)).strip()
    cab = re.split(r'(?m)^\s*DANFE\s*$', t or '', maxsplit=1)[0]
    linhas = [l.strip() for l in cab.split('\n') if l.strip()]
    for i, l in enumerate(linhas):
        m_mun = re.fullmatch(r'([A-ZÀ-Ú][A-ZÀ-Ú ]+?)\s*\(([A-Z]{2})\)', l)
        if m_mun and i > 0:
            d['municipio'], d['uf'] = m_mun.group(1).strip(), m_mun.group(2)
            if re.fullmatch(r'[A-ZÀ-Ú][A-ZÀ-Ú ]+', linhas[i - 1]):
                d['bairro'] = linhas[i - 1]
        m_end = re.fullmatch(r'((?:RUA|AV|AVENIDA|ALAMEDA|TRAVESSA|PRACA|ESTRADA|RODOVIA)\b[^,]*),\s*(\d+)\s*(.*)', l)
        if m_end:
            d['logradouro'], d['numero'] = m_end.group(1).strip(), m_end.group(2)
            d['complemento'] = m_end.group(3).strip() or None
        m_cep = re.fullmatch(r'CEP:?\s*(\d{5})-?(\d{3})', l)
        if m_cep:
            d['cep'] = m_cep.group(1) + m_cep.group(2)
        m_fone = re.fullmatch(r'TELEFONE:?\s*(\(\d{2}\)\s*\d{4,5}-\d{4})', l)
        if m_fone:
            d['telefone'] = m_fone.group(1)
    m_ie = re.search(r'INSCRI[ÇC][ÃA]O\s+ESTADUAL[^\n]*\n\s*(\d{6,14})\s*$', letterhead or '', re.IGNORECASE | re.MULTILINE)
    if m_ie:
        d['inscricao_estadual'] = m_ie.group(1)
    return d


def natureza_operacao(t: str, letterhead: str) -> Optional[str]:
    """Natureza do recorte do letterhead (leitura completa) - aceita so se a
    leitura de pagina inteira (que perde letras no inicio: "Rem de bem...")
    termina com o mesmo texto."""
    rot = r'NATUREZA\s+DA\s+OPERA[ÇC][ÃA]O'
    a = _proxima_linha(letterhead, rot)
    m = re.search(rot + r'[^\n]*\n', t or '', re.IGNORECASE)
    if not a or len(a) < 20 or not m:
        return None
    # Valor da pagina inteira: ate 4 linhas abaixo do rotulo (a caixa
    # vizinha "INSCRICAO ESTADUAL" se intercala).
    seguintes = [l.strip() for l in t[m.end():].split('\n') if l.strip()][:4]
    if any(len(l) >= 20 and a.lower().endswith(l[-20:].lower()) for l in seguintes):
        return a
    return None


def protocolo(t: str) -> Tuple[Optional[str], Optional[str], Optional[str]]:
    """"PROTOCOLO DE AUTORIZACAO DF USO -\\n129261308293034 - 06/11/2026 09:21:04"."""
    m = re.search(r'PROTOCOLO\s+DE\s+AUTORIZA[ÇC][ÃA]O\s+D[EF]\s+USO[^\n]*\n\s*(\d{15})\s*-?\s*'
                  r'(\d{2}/\d{2}/\d{4})\s+(\d{2}:\d{2}:\d{2})', t or '', re.IGNORECASE)
    return (m.group(1), m.group(2), m.group(3)) if m else (None, None, None)


def tipo_operacao(t: str) -> Optional[str]:
    m = re.search(r'0\s*-\s*Entrada\s*\[\s*([01])\s*\]', t or '', re.IGNORECASE)
    return m.group(1) if m else None


def datas(t: str) -> Dict[str, Optional[str]]:
    data = r'(\d{2}/\d{2}/\d{4})'
    def _apos(rot, padrao):
        m = re.search(rot + r'\s*\n\s*(?:\n\s*)*' + padrao + r'\s*$', t or '', re.IGNORECASE | re.MULTILINE)
        return m.group(1) if m else None
    return {
        'emissao': _apos(r'DATA\s+DA\s+EMISS[ÃA]O', data),
        'saida': _apos(r'DATA\s+DE\s+SA[ÍI]DA\s*/\s*ENTRADA', data),
        'hora_saida': _apos(r'HORA\s+DE\s+SA[ÍI]DA', r'(\d{2}:\d{2}:\d{2})'),
    }


# --- destinatario ------------------------------------------------------------

def destinatario(t: str, endereco_recorte: str, bairro_recorte: str) -> Dict[str, Optional[str]]:
    d: Dict[str, Optional[str]] = dict.fromkeys(
        ('razao_social', 'cnpj', 'logradouro', 'numero', 'complemento', 'bairro', 'cep', 'municipio',
         'uf', 'telefone'))
    sec = re.split(r'DESTINAT[ÁA]RIO\s*/\s*REMETENTE', t or '', flags=re.IGNORECASE)[-1]
    sec = re.split(r'C[ÁA]LCULO\s+DO\s+IMPOSTO', sec, flags=re.IGNORECASE)[0]
    nome = _proxima_linha(sec, r'NOME\s*/?\s*RAZ[ÃA]O\s+SOCIAL')
    if nome and re.fullmatch(r'[A-ZÀ-Ú0-9][A-ZÀ-Ú0-9 &.\-/]+', nome):
        d['razao_social'] = nome
    m = re.search(r'CNPJ\s*/\s*CPF\s*\n\s*(\d{2}\.\d{3}\.\d{3}/\d{4}-\d{2})', sec, re.IGNORECASE)
    if m:
        d['cnpj'] = m.group(1)
    # Linha fundida da pagina inteira: "<endereco><bairro> <cep>".
    m = re.search(r'BAIRRO\s*/?\s*DISTRITO\s+CEP\s*\n\s*([^\n]+?)\s+(\d{5}-\d{3})\s*$', sec,
                  re.IGNORECASE | re.MULTILINE)
    if m:
        d['cep'] = m.group(2).replace('-', '')
        fundida = re.sub(r'\s', '', m.group(1))
        end, bai = endereco_recorte.strip(' |)]'), bairro_recorte.strip(' |)]')
        if end and bai and fundida == re.sub(r'\s', '', end + bai):
            d['bairro'] = bai
            m_e = re.fullmatch(r'(.*?[A-ZÀ-Ú])\s*,?\s+(\d+|S/?N)\b\s*(.*)', end)
            if m_e:
                d['logradouro'], d['numero'] = m_e.group(1).strip(), m_e.group(2)
                d['complemento'] = m_e.group(3).strip() or None
    m = re.search(r'MUNIC[ÍI]PIO\s*\n\s*(?:\n\s*)*([A-ZÀ-Ú][A-ZÀ-Ú ]+?)\s*\(', sec, re.IGNORECASE)
    if m:
        d['municipio'] = m.group(1).strip()
    # A linha FONE/FAX/UF sai DEPOIS do rotulo "CALCULO DO IMPOSTO" na ordem
    # do OCR: busca ate o bloco do transportador.
    ate_transp = re.split(r'DESTINAT[ÁA]RIO\s*/\s*REMETENTE', t or '', flags=re.IGNORECASE)[-1]
    ate_transp = re.split(r'TRANSPORTADOR\s*/\s*VOLUMES', ate_transp, flags=re.IGNORECASE)[0]
    m = re.search(r'FONE\s*/\s*FAX\s+UF[^\n]*\n\s*(\(\d{2}\)\s*\d{4,5}-\d{4})\s+([A-Z]{2})\b', ate_transp,
                  re.IGNORECASE)
    if m:
        d['telefone'], d['uf'] = m.group(1), m.group(2)
    return d


# --- calculo do imposto -----------------------------------------------------

def grade_calculo(t: str, calculo_txt: str) -> Optional[Dict[str, float]]:
    """1a linha de valores do recorte da grade (BC, ICMS, BC ST, ICMS ST,
    total dos produtos - 5 colunas) + FRETE/SEGURO/DESCONTO e IPI/APROX.
    TRIBUTOS/TOTAL DA NOTA da pagina inteira (3 rotulos, 3 valores cada).
    "Outras despesas" nao sai legivel: so e aceita como ZERO quando a
    identidade contabil fecha sem ela; qualquer sobra invalida a grade."""
    linhas = [l.strip() for l in (calculo_txt or '').split('\n')
              if re.fullmatch(r'[\d.,\s"]+', l.strip() or 'x')]
    if not linhas:
        return None
    row1 = re.findall(r'\d+[.,]\d{2}', linhas[0])
    if len(row1) != 5:
        return None
    bc, icms, bc_st, st, v_prod = (float(v.replace('.', '').replace(',', '.')) if ',' in v else float(v)
                                   for v in row1)
    m_f = re.search(r'VALOR\s+DO\s+FRETE[^\n]*DESCONTO\s*\n\s*(?:\n\s*)*(' + _MONEY + r')\s+(' + _MONEY
                    + r')\s+(' + _MONEY + r')\s*$', t or '', re.IGNORECASE | re.MULTILINE)
    m_n = re.search(r'VALOR\s+DO\s+IPI?[^\n]*TOTAL\s+DA\s+NOTA\s*\n\s*(' + _MONEY + r')\s+(' + _MONEY
                    + r')\s+(' + _MONEY + r')\s*$', t or '', re.IGNORECASE | re.MULTILINE)
    if not (m_f and m_n):
        return None
    frete, seguro, desconto = (_num(v) for v in m_f.groups())
    ipi, _aprox, v_nota = (_num(v) for v in m_n.groups())
    outras = round(v_nota - (v_prod - desconto + st + frete + seguro + ipi), 2)
    if abs(outras) >= 0.01:
        return None
    return {'base_calculo_icms': bc, 'valor_icms': icms, 'base_calculo_icms_st': bc_st,
            'valor_icms_st': st, 'valor_total_produtos': v_prod, 'valor_frete': frete,
            'valor_seguro': seguro, 'desconto': desconto, 'outras_despesas': 0.0,
            'valor_ipi': ipi, 'valor_total_nota': v_nota}


# --- transportador ----------------------------------------------------------

def transportador(t: str) -> Dict[str, Optional[str]]:
    d: Dict[str, Optional[str]] = dict.fromkeys(
        ('razao_social', 'frete_por_conta', 'municipio', 'uf', 'especie', 'peso_bruto', 'peso_liquido'))
    sec = re.split(r'TRANSPORTADOR\s*/\s*VOLUMES\s+TRANSPORTADOS', t or '', flags=re.IGNORECASE)[-1]
    nome = _proxima_linha(sec, r'RAZ[ÃA]O\s+SOCIAL')
    if nome and re.fullmatch(r'[A-Za-zÀ-ú][A-Za-zÀ-ú0-9 &.\-]+', nome):
        d['razao_social'] = nome
    # "1 - Dest." sai "| - Dest.": o digito vira barra, a PALAVRA impressa
    # ao lado ("Dest.") identifica a modalidade.
    m = re.search(r'FRETE\s+POR\s+CONTA\s*\n\s*[^\n]{0,4}-\s*(Emit|Rem|Dest|Terc|Sem)', sec, re.IGNORECASE)
    if m:
        d['frete_por_conta'] = {'EMIT': '0', 'REM': '0', 'DEST': '1', 'TERC': '2', 'SEM': '9'}[m.group(1).upper()]
    m = re.search(r'MUNIC[ÍI]PIO\s*\n\s*(?:\n\s*)*([A-ZÀ-Ú][A-ZÀ-Ú ]+?)\s*\(([A-Z]{2})\)', sec, re.IGNORECASE)
    if m:
        d['municipio'], d['uf'] = m.group(1).strip(), m.group(2)
    m = re.search(r'QUANTIDADE\s+ESP\S*\s*\n[^\n]*?([A-Z][A-Za-z]{3,})\s*$', sec, re.MULTILINE)
    if m:
        d['especie'] = m.group(1)
    m = re.search(r'PESO\s+BRUTO\s+PESO\s+L[ÍI]QUIDO\s*\n\s*\S+\s+(\d+,\d{3})\s+(\d+,\d{3})\s*$', sec,
                  re.IGNORECASE | re.MULTILINE)
    if m:
        d['peso_bruto'], d['peso_liquido'] = m.group(1), m.group(2)
    return d


# --- item -------------------------------------------------------------------

def _campos_leitura(leitura: str) -> Dict[str, Optional[str]]:
    linha = (leitura or '').split('\n')[0]
    d: Dict[str, Optional[str]] = dict.fromkeys(('codigo', 'descricao', 'ncm', 'orig_cst', 'cfop', 'unidade', 'valores'))
    m = re.match(r'^\W*([A-Z0-9][A-Z0-9 ]{3,20}?)\s*[|\]]\s*(.+?)\s*\|\s*(\d{8})\b(.*)$', linha)
    if not m:
        return d
    d['codigo'] = m.group(1).replace(' ', '')
    d['descricao'] = re.sub(r'\s+', ' ', m.group(2)).strip()
    d['ncm'] = m.group(3)
    resto = m.group(4)
    m_cst = re.match(r'\s*[|\[\]]?\s*[1|\[]?(\d)\s+(\d{2})\b(.*)$', resto)
    if m_cst:
        d['orig_cst'] = m_cst.group(1) + m_cst.group(2)
        resto = m_cst.group(3)
    m_cfop = re.match(r'\W*(\d{4})\b', resto)
    if m_cfop:
        d['cfop'] = m_cfop.group(1)
    m_un = re.search(r'\b(UN|UNID|PC|CX|KG)\b', resto)
    if m_un:
        d['unidade'] = m_un.group(1)
    m_val = re.search(r'(' + _MONEY + r')\s+(' + _MONEY + r')\s*$', resto)
    if m_val:
        d['valores'] = f'{m_val.group(1)} {m_val.group(2)}'
    return d


def item_por_maioria(leituras: List[str], texto_num: str) -> Dict[str, Optional[str]]:
    """Cada campo da linha do item por MAIORIA entre as leituras do recorte.
    Quantidade: total / unitario (votados) inteiro, conferido com a
    quantidade lida no recorte numerico ("UN 3 206,76")."""
    campos = [_campos_leitura(l) for l in leituras]
    d = {k: _maioria([c[k] for c in campos])
         for k in ('codigo', 'descricao', 'ncm', 'orig_cst', 'cfop', 'unidade', 'valores')}
    d['quantidade'] = d['valor_unitario'] = d['valor_total'] = None
    if d['valores']:
        unit, total = (_num(v) for v in d['valores'].split())
        qtd = round(total / unit, 4) if unit else 0
        m_q = re.search(r'\bUN\s*\|?\s*(\d+)\s+' + re.escape(d['valores'].split()[1]), texto_num or '')
        if qtd and qtd == int(qtd) and m_q and int(m_q.group(1)) == int(qtd):
            d['quantidade'], d['valor_unitario'], d['valor_total'] = str(int(qtd)), str(unit), str(total)
    return d


def informacoes_complementares(t: str) -> Optional[str]:
    """Texto das informacoes complementares. O DANFE quebra a linha na
    LARGURA da caixa, no meio da palavra ("...pelo Simpl" / "es Nacional"):
    linha cheia (>= 60 caracteres) emenda sem espaco, as demais com espaco."""
    m = re.search(r'INFORMA[ÇC][ÕO]ES\s+COMPLEMENTARES\s*\n+(.+?)\n+RESERVADO\s+AO\s+FISCO', t or '',
                  re.IGNORECASE | re.DOTALL)
    if not m:
        return None
    linhas = [l.strip() for l in m.group(1).split('\n') if l.strip()]
    texto = ''
    for i, l in enumerate(linhas):
        texto += l if i == 0 else (('' if len(linhas[i - 1]) >= 60 else ' ') + l)
    return texto or None
