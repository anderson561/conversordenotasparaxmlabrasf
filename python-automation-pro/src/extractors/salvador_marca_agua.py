"""Nota Salvador/BA escaneada com marca d'água diagonal sobre os BLOCOS DE
ENTIDADE (prestador e tomador) — votação entre várias releituras.

Achado real 2026-12-04, nota nº 00069657 (SERVDONTO - PLANO DE ASSISTENCIA
ODONTOLOGICA LTDA -> SOHO RESTAURANTE LTDA.): o carimbo "O ISS DEVE SER
RETIDO" (pontilhado preto, mesma cor do texto) atravessa o rótulo
"PRESTADOR DE SERVIÇOS" (lido "PRESDAD RVIÇOS") E o "TOMADOR DE SERVIÇOS"
(lido "TOMADOR DE SERV s UIREN"). Nenhuma leitura isolada recupera os dois
blocos: cada combinação zoom × filtro de mediana × PSM acerta campos
diferentes e erra outros (o "D" de "SERVDONTO" sai "B" na maioria delas).
Este módulo só faz a parte de TEXTO: recebe as leituras (o recorte das
imagens fica em `SPPdfExtractor._ocr_recut_entidades_marca_agua_salvador`)
e devolve cada campo por maioria — campo sem maioria fica de fora (o
extrator mantém o comportamento de antes para ele) e vira aviso.
"""
import re
import unicodedata
from collections import Counter
from typing import Callable, Dict, List, Optional

# Marcadores sintéticos (prefixo "SSA_", ver `_ocr_page`).
MARCADOR_EVIDENCIA = 'SSA_MARCA_AGUA_TOMADOR'
MARCADOR_AVISO = 'SSA_MARCA_AGUA_AVISO:'
MARCADOR_DISCRIMINACAO = 'SSA_DISCRIMINACAO_ILEGIVEL'

_CNPJ_LIDO = re.compile(r'(?<!\d)\d{2}[.:,]?\s?\d{3}[.:,]?\s?\d{3}\s?/\s?\d{4}\s?[-.]?\s?\d{2}(?!\d)')
_IM_LIDA = re.compile(r'(?<!\d)\d{2}[.:,]?\s?\d{3}[.:,]?\s?\d{3}\s?/\s?\d{3}\s?[-.]\s?\d{2}(?!\d)')
_RAZAO_LIDA = re.compile(
    r'[A-ZÀ-Ý][A-ZÀ-Ý0-9 .,&/\-]{3,90}?\b(?:LTDA|EPP|EIRELI|S/A|S\.A)\b')
_SEPARADOR = re.compile(r'\s+[-–]\s+')


def sem_acento(texto: str) -> str:
    return unicodedata.normalize('NFKD', texto).encode('ascii', 'ignore').decode('ascii')


def votar(candidatos: List[str], min_votos: int = 2) -> Optional[str]:
    """Candidato mais lido, com pelo menos `min_votos` e vantagem estrita
    sobre o 2º (empate = nenhuma leitura confiável)."""
    cont = Counter(c for c in candidatos if c)
    if not cont:
        return None
    ordem = cont.most_common(2)
    (topo, n), segundo = ordem[0], (ordem[1][1] if len(ordem) > 1 else 0)
    return topo if n >= min_votos and n > segundo else None


def votar_palavras(frases: List[str], min_votos: int = 2) -> Optional[str]:
    """Maioria palavra a palavra entre frases com o número de palavras mais
    frequente. Grafias que só diferem no acento são a mesma palavra; se as
    leituras divergem no acento, grava sem acento (o filtro de mediana apaga
    acento verdadeiro e a marca d'água cria acento falso — nenhum dos dois é
    confiável). Qualquer posição sem maioria -> `None`."""
    listas = [f.split() for f in frases if f and f.split()]
    n_palavras = votar([str(len(lst)) for lst in listas], min_votos)
    if not n_palavras:
        return None
    listas = [lst for lst in listas if len(lst) == int(n_palavras)]
    saida = []
    for pos in range(int(n_palavras)):
        grafias = [lst[pos] for lst in listas]
        chave = votar([sem_acento(g).upper() for g in grafias], min_votos)
        if not chave:
            return None
        do_grupo = {g for g in grafias if sem_acento(g).upper() == chave}
        saida.append(do_grupo.pop() if len(do_grupo) == 1 else sem_acento(Counter(
            g for g in grafias if sem_acento(g).upper() == chave).most_common(1)[0][0]))
    return ' '.join(saida)


def cnpj_votado(leituras: List[str], valida: Callable[[str], bool]) -> Optional[str]:
    """CNPJ (14 dígitos, DV conferido) mais lido entre as leituras."""
    cands = []
    for leitura in leituras:
        for m in _CNPJ_LIDO.finditer(leitura):
            d = re.sub(r'\D', '', m.group(0))
            if len(d) == 14 and valida(d):
                cands.append(d)
                break
    return votar(cands)


def im_votada(leituras: List[str]) -> Optional[str]:
    """Inscrição Municipal Salvador ("NN.NNN.NNN/NNN-NN", sem DV) por maioria."""
    cands = []
    for leitura in leituras:
        m = _IM_LIDA.search(leitura)
        if m:
            d = re.sub(r'\D', '', m.group(0))
            if len(d) == 13:
                cands.append(f'{d[0:2]}.{d[2:5]}.{d[5:8]}/{d[8:11]}-{d[11:13]}')
    return votar(cands)


def _runs_antes_do_com(leituras: List[str]) -> List[str]:
    """Sequências de letras logo antes de ".com"/",om"/";gom" (o "@" e o
    ponto quase nunca sobrevivem; a parte local do e-mail costuma vir colada
    ao domínio: "notasfiscaisgliservdonto, om.br")."""
    runs = []
    for leitura in leituras:
        for m in re.finditer(r'([A-Za-z]{4,})\s?[.,:;]?\s?[cg]?\s?[o0]\s?m\b', leitura):
            runs.append(m.group(1).upper())
    return runs


def corrigir_pelo_email(palavra: str, leituras: List[str]) -> str:
    """`palavra` (da razão social votada) que difere em UMA letra do fim do
    domínio do e-mail da mesma entidade, lido igual em 2+ leituras, fica
    com a grafia do e-mail. Senão devolve `palavra` inalterada."""
    base = sem_acento(palavra).upper()
    if len(base) < 6:
        return palavra
    cands = []
    for run in _runs_antes_do_com(leituras):
        fim = run[-len(base):]
        if len(fim) == len(base) and sum(a != b for a, b in zip(base, fim)) == 1:
            cands.append(fim)
    return votar(cands) or palavra


def razao_votada(leituras: List[str]) -> Optional[str]:
    """Razão social (linha em CAIXA ALTA terminada em LTDA/EPP/...) por
    maioria palavra a palavra; cada palavra passa por `corrigir_pelo_email`
    — a marca d'água troca o "D" de "SERVDONTO" por "B" na maioria das
    leituras, e o e-mail "notasfiscais@servdonto.com.br" (outra faixa da
    mesma caixa) sai com o "d" limpo."""
    frases = []
    for leitura in leituras:
        for ln in leitura.split('\n'):
            m = _RAZAO_LIDA.search(ln)
            if m:
                palavras = [re.sub(r'^[^\wÀ-ÿ-]+|[^\wÀ-ÿ.-]+$', '', w) for w in m.group(0).split()]
                frases.append(' '.join(w for w in palavras if w))
                break
    razao = votar_palavras(frases)
    if not razao:
        return None
    return ' '.join(corrigir_pelo_email(w, leituras) for w in razao.split())


def endereco_votado(leituras: List[str]) -> Dict[str, Optional[str]]:
    """Linha "<logradouro> <número>[, <complemento> -] <bairro> - Salvador -
    CEP: NNNNN-NNN[ - BA|/BA]" decomposta e votada por componente.
    Complemento só entra com maioria; se havia complemento impresso e as
    leituras não concordam, `complemento_ilegivel` = True (vira aviso)."""
    logrs, nums, bairros, ceps, comps = [], [], [], [], []
    tem_comp = 0
    for leitura in leituras:
        for ln in leitura.split('\n'):
            m_cep = re.search(r'(\d{5})\s?-?\s?(\d{3})\D*$', ln)
            m_cid = re.search(r'\bSalv\w*', ln)
            if not (m_cep and m_cid and m_cid.start() < m_cep.start()):
                continue
            ceps.append(m_cep.group(1) + m_cep.group(2))
            esquerda = ln[:m_cid.start()].strip()
            m_ln = re.match(r'^([A-Za-zÀ-ÿ][A-Za-zÀ-ÿ. ]*[A-Za-zÀ-ÿ.])\s+(\d{2,})[,.:;]?\s+(.*)$', esquerda)
            if not m_ln:
                break
            logrs.append(re.sub(r'\s+', ' ', m_ln.group(1)))
            nums.append(m_ln.group(2))
            partes = [p for p in _SEPARADOR.split(m_ln.group(3).strip(' -–.:;=+\'"')) if p.strip()]
            if partes:
                bairro = partes[-1].strip(' -–.,:;=+\'"')
                if re.fullmatch(r'[A-ZÀ-Ý][A-ZÀ-Ý ]+', bairro):
                    bairros.append(bairro)
                if len(partes) > 1:
                    tem_comp += 1
                    comps.append(' '.join(partes[:-1]).strip(' ,.:;'))
            break
    complemento = votar(comps) if tem_comp else None
    return {
        'logradouro': votar_palavras(logrs),
        'numero': votar(nums),
        'complemento': complemento,
        'complemento_ilegivel': bool(tem_comp * 2 >= max(len(nums), 1) and not complemento),
        'bairro': votar_palavras(bairros),
        'cep': votar(ceps),
    }


def _fmt_cnpj(d: str) -> str:
    return f'{d[0:2]}.{d[2:5]}.{d[5:8]}/{d[8:12]}-{d[12:14]}'


def bloco_entidade(rotulo: str, leituras: List[str], valida_cnpj: Callable[[str], bool],
                   avisos: List[str]) -> str:
    """Bloco "<rótulo> / CPF/CNPJ / Inscrição Municipal / Nome/Razão Social /
    Endereço" com os campos votados, no formato que `_extrair_entidade`
    reconhece. Sem CNPJ E razão por maioria devolve '' (nada a prepender —
    o extrator fica com a leitura de página inteira, como antes)."""
    cnpj = cnpj_votado(leituras, valida_cnpj)
    razao = razao_votada(leituras)
    if not (cnpj and razao):
        return ''
    nome = 'prestador' if rotulo.startswith('PRESTADOR') else 'tomador'
    linhas = [rotulo, 'CPF/CNPJ:', _fmt_cnpj(cnpj)]
    im = im_votada(leituras)
    if im:
        linhas += ['Inscrição Municipal:', im]
    else:
        avisos.append(f"Inscrição Municipal do {nome} ilegível sob a marca d'água - conferir na nota")
    linhas += ['Nome/Razão Social:', razao]
    end = endereco_votado(leituras)
    if end['logradouro'] and end['numero'] and end['bairro'] and end['cep']:
        comp = f", {end['complemento']}" if end['complemento'] else ''
        cep = f"{end['cep'][:5]}-{end['cep'][5:]}"
        linhas += ['Endereço:', f"{end['logradouro']} {end['numero']}{comp} - {end['bairro']} - "
                                f"Salvador - CEP: {cep} - BA"]
        if end['complemento_ilegivel']:
            avisos.append(f"Complemento do endereço do {nome} ilegível sob a marca d'água "
                          "(omitido) - conferir na nota")
    else:
        avisos.append(f"Endereço do {nome} ilegível sob a marca d'água - conferir na nota")
    return '\n'.join(linhas) + '\n'


def grade_por_identidade(texto: str, val_serv: float, base: float):
    """Grade de valores ilegível (marca d'água sobre "Valor do ISS" e
    sobre metade da 2ª linha): fecha Alíquota/ISS/retenções por DUAS
    identidades independentes, ambas com valores LIDOS na página —
    Base × Alíquota (alíquota lida, ≤ 5%) e Serviços − Líquido (líquido
    lido) têm de dar o MESMO ISS, ao centavo. Só vale com o texto fixo
    "O ISS desta Nota Salvador será RETIDO pelo Tomador" (é ele que faz o
    Líquido descontar o ISS) e com as retenções federais da 2ª linha lidas
    como 0,00 — a identidade prova que a soma delas é zero.
    Devolve (alíquota, iss, líquido) ou `None`."""
    if not (val_serv > 0 and abs(base - val_serv) < 0.005):
        return None
    if not re.search(r'ISS\s+desta\s+Nota\s+Salvador\s+ser[áa]\s+RETIDO\s+pelo\s+Tomador', texto, re.IGNORECASE):
        return None
    m1 = re.search(r'Dedu[çc][õo]es[^\n]*\n\s*([^\n]+)', texto)
    m2 = re.search(r'\bINSS\b[^\n]*\n\s*([^\n]+)', texto)
    if not (m1 and m2):
        return None
    m_aliq = re.search(r'(?<![\d.,])(\d)[,.]?(\d{2})\s*%', m1.group(1))
    if not m_aliq:
        return None
    aliq = int(m_aliq.group(1) + m_aliq.group(2)) / 10000
    if not 0 < aliq <= 0.05:
        return None
    nums = re.findall(r'\d{1,3}(?:\.\d{3})*,\d{2}', m2.group(1))
    if len(nums) < 2 or any(n != '0,00' for n in nums[:-1]):
        return None
    liquido = float(nums[-1].replace('.', '').replace(',', '.'))
    iss = round(base * aliq, 2)
    if abs((val_serv - liquido) - iss) > 0.005:
        return None
    return aliq, iss, liquido
