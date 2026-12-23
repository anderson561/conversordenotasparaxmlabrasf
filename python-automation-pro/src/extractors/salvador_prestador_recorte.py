"""Nota Salvador/BA escaneada cujo bloco do PRESTADOR sai EMBARALHADO na
leitura de página inteira — releitura do bloco isolado, por maioria.

Achado real 2026-12-17, nota nº 00008799 (NORTE SOLUCOES CONTABEIS
SOCIEDADE SIMPLES -> RG RESTAURANTE LTDA, `Scan2026-12-17_083635.pdf`
pág. 2): a releitura da razão social do prestador (que só aceita razão
terminada em LTDA/ME/S.A.) pega a do TOMADOR e a emenda insere o
"Nome/Razão Social" dele dentro do quadro do prestador (entre a razão
social e o endereço); a leitura de página inteira ainda
lê o CNPJ "49.586.312/0001-18" como "49.596..." (reprova o DV), destrói a
Inscrição Municipal ("00.936 S34100 140.") e perde o início da linha de
endereço ("+ EDIF AGENOR..." no lugar de "Rua Politeama 48 , EDIF...").
Resultado: CNPJ sentinela, razão social com o rótulo e o nome do tomador
colados, logradouro "+ EDIF AGENOR CERQUEIRA SALA" e número "S/N".

O quadro do prestador recortado SOZINHO (do rótulo "PRESTADOR" até a
altura do 2º "Nome/Razão Social", sem o logotipo à direita) sai em ordem e
legível. Cada campo é decidido por maioria entre leituras independentes
(zoom × PSM × idioma); o CNPJ só conta leituras que fecham o DV. Campo sem
maioria fica de fora; sem CNPJ, razão e endereço votados, nada muda.

Este módulo é só a parte de TEXTO (gate, votação e o bloco sintético); o
recorte das imagens fica em
`SPPdfExtractor._ocr_recut_bloco_prestador_salvador`.
"""
import re
from collections import Counter
from typing import Callable, Dict, List, Optional

# Linha sintética prependida ao texto quando o quadro foi reescrito: é o gate
# das convenções próprias desta variante no extrator (Código de Verificação
# com hífen e CNAE impressos, como na nota nº 00008799 - pedido do usuário).
MARCA_RECORTE = 'SSA_PRESTADOR_RECORTADO'

_ROTULO_NOME = re.compile(r'Nome\s*/?\s*Raz[ãa]o\s+Social', re.IGNORECASE)
_ROTULO_ENDERECO = re.compile(r'Ender\w{0,3}[çcg]o\s*:?', re.IGNORECASE)
_ROTULO_EMAIL = re.compile(r'^E-?mail', re.IGNORECASE)
_CNPJ_LIDO = re.compile(r'(?<!\d)\d{2}[.,]?\d{3}[.,]?\d{3}\s?/\s?\d{4}\s?-?\s?\d{2}(?!\d)')
_IM_LIDA = re.compile(r'(?<!\d)\d{2}[.,]\d{3}[.,]\d{3}\s?/\s?\d{3}\s?-\s?\d{2}(?!\d)')


def segmento_prestador(texto: str) -> Optional[str]:
    """Trecho da leitura de página inteira do rótulo "PRESTADOR DE SERVIÇOS"
    até o fim da 1ª linha com "CEP" depois do 1º rótulo "Endereço" (a linha
    de endereço do prestador), ou `None`."""
    m_ini = re.search(r'PRESTADOR\s+DE\s+SERVI[ÇC]OS', texto, re.IGNORECASE)
    if not m_ini:
        return None
    m_end = _ROTULO_ENDERECO.search(texto, m_ini.end())
    if not m_end:
        return None
    pos = m_end.end()
    for linha in texto[pos:].split('\n'):
        if 'CEP' in linha:
            fim = texto.index(linha, pos) + len(linha)
            return texto[m_ini.start():fim]
    return None


def precisa_recorte(texto: str, cnpj_valido: Callable[[str], bool]) -> bool:
    """Evidência do embaralhamento: dentro do quadro do prestador (até o 1º
    "Endereço") há DOIS rótulos "Nome/Razão Social" — o do tomador veio parar
    ali — e nenhum CNPJ que feche o DV. Roda sobre o texto ACUMULADO do
    `_ocr_page` (depois da emenda da razão social do prestador, que é quem
    insere o 2º rótulo nesta nota), não sobre a leitura de página crua."""
    seg = segmento_prestador(texto)
    if not seg:
        return False
    ate_endereco = seg[:_ROTULO_ENDERECO.search(seg).start()]
    if len(_ROTULO_NOME.findall(ate_endereco)) < 2:
        return False
    return not any(cnpj_valido(re.sub(r'\D', '', c)) for c in _CNPJ_LIDO.findall(ate_endereco))


def votar(candidatos: List[str], min_votos: int = 2) -> Optional[str]:
    """Candidato mais lido, com pelo menos `min_votos` e vantagem estrita
    sobre o 2º (empate = nenhuma leitura confiável)."""
    cont = Counter(c for c in candidatos if c)
    if not cont:
        return None
    ordem = cont.most_common(2)
    (topo, n), segundo = ordem[0], (ordem[1][1] if len(ordem) > 1 else 0)
    return topo if n >= min_votos and n > segundo else None


def _linha_apos(linhas: List[str], rotulo: re.Pattern) -> Optional[str]:
    for i, ln in enumerate(linhas):
        if rotulo.search(ln):
            resto = rotulo.split(ln, maxsplit=1)[-1].strip(' :')
            if resto:
                return resto
            for prox in linhas[i + 1:]:
                if prox.strip():
                    return prox.strip()
            return None
    return None


def _normaliza_endereco(linha: str) -> Optional[str]:
    """"Rua Politeama 48 |, EDIF ... SALA- CENTRO - Salvador - CEP: 40020-605 - BA"
    -> forma canônica (borda "|" fora, espaços únicos, " , " e " - ")."""
    if not linha or not re.search(r'CEP\s*:?\s*\d{5}-?\d{3}', linha):
        return None
    s = linha.replace('|', ' ')
    s = re.sub(r'\s*,\s*', ' , ', s)
    s = re.sub(r'\s*-\s+|\s+-\s*', ' - ', s)
    s = re.sub(r'\s{2,}', ' ', s).strip(' .')
    return s


def _normaliza_razao(linha: Optional[str]) -> Optional[str]:
    if not linha:
        return None
    s = re.sub(r'\s{2,}', ' ', linha.replace('|', ' ')).strip(' .,;:')
    # Só caixa alta, letras/dígitos/pontuação de razão social.
    return s if re.fullmatch(r"[A-ZÀ-Ý0-9][A-ZÀ-Ý0-9 .,&/'\-]{3,100}", s) else None


def campos_votados(leituras: List[str], cnpj_valido: Callable[[str], bool]) -> Dict[str, str]:
    """Campos do quadro do prestador decididos por maioria entre as
    leituras do recorte: 'cnpj' (14 dígitos, só leituras com DV válido),
    'im' (formato Salvador NN.NNN.NNN/NNN-NN), 'razao' e 'endereco'."""
    cnpjs, ims, razoes, enderecos = [], [], [], []
    for texto in leituras:
        linhas = [ln for ln in (texto or '').split('\n')]
        for c in _CNPJ_LIDO.findall(texto or ''):
            d = re.sub(r'\D', '', c)
            if len(d) == 14 and cnpj_valido(d):
                cnpjs.append(d)
        for im in _IM_LIDA.findall(texto or ''):
            ims.append(re.sub(r'\s', '', im).replace(',', '.'))
        razoes.append(_normaliza_razao(_linha_apos(linhas, _ROTULO_NOME)))
        enderecos.append(_normaliza_endereco(_linha_apos(linhas, _ROTULO_ENDERECO)))
    campos = {
        'cnpj': votar(cnpjs),
        'im': votar(ims),
        'razao': votar(razoes),
        'endereco': votar(enderecos),
    }
    return {k: v for k, v in campos.items() if v}


def bloco_sintetico(campos: Dict[str, str]) -> Optional[str]:
    """Quadro do prestador reescrito na ordem e com os rótulos da variante
    limpa do layout ("CPF/CNPJ:\\n<cnpj>\\nInscrição Municipal:\\n<im>\\n
    Nome/Razão Social:\\n<razão>\\nEndereço:\\n<linha>"). `None` sem CNPJ,
    razão e endereço votados."""
    if not all(campos.get(k) for k in ('cnpj', 'razao', 'endereco')):
        return None
    d = campos['cnpj']
    linhas = ["PRESTADOR DE SERVIÇOS", "CPF/CNPJ:",
              f"{d[0:2]}.{d[2:5]}.{d[5:8]}/{d[8:12]}-{d[12:14]}"]
    if campos.get('im'):
        linhas += ["Inscrição Municipal:", campos['im']]
    linhas += ["Nome/Razão Social:", campos['razao'], "Endereço:", campos['endereco']]
    return "\n".join(linhas)


def reescrever(best_text: str, texto_original: str, campos: Dict[str, str]) -> str:
    """Troca, em `best_text`, o trecho embaralhado do prestador (ver
    `segmento_prestador`, medido na leitura de página inteira) pelo bloco
    sintético, com `MARCA_RECORTE` na última linha. Sem bloco ou sem o trecho no
    texto acumulado, devolve `best_text` intacto."""
    seg = segmento_prestador(texto_original)
    bloco = bloco_sintetico(campos)
    if not seg or not bloco or seg not in best_text:
        return best_text
    # A marca vai no FIM: na 1ª linha ela desloca o parse do prestador.
    return best_text.replace(seg, bloco, 1).rstrip('\n') + f"\n{MARCA_RECORTE}\n"
