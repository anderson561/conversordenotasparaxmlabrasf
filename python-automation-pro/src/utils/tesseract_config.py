"""Resolução do executável do Tesseract OCR (um único lugar para o app todo).

Ordem de resolução:

1. Variável de ambiente ``TESSERACT_CMD`` — caminho completo do
   ``tesseract.exe``, para instalações fora do local padrão. Se ela apontar
   para um arquivo que não existe, é ignorada (segue para o próximo passo).
2. Caminho padrão do instalador Windows:
   ``C:\\Program Files\\Tesseract-OCR\\tesseract.exe``.
3. ``tesseract`` no PATH — o padrão do próprio ``pytesseract``, usado quando
   nenhum dos anteriores existe (``tesseract_cmd`` não é alterado).

A pasta de idiomas (tessdata) não é configurada aqui: o próprio Tesseract lê
a variável de ambiente ``TESSDATA_PREFIX`` quando ela está definida.

``verificar_tesseract`` (fim do módulo) diz se o Tesseract está utilizável —
executável respondendo e idiomas ``por``/``eng`` instalados — para o aviso da
GUI e a falha clara na conversão de PDF escaneado.
"""
import os
import re
import shutil
import subprocess
import threading
from dataclasses import dataclass, field
from typing import FrozenSet, Optional, Tuple

ENV_TESSERACT_CMD = "TESSERACT_CMD"
CAMINHO_PADRAO_TESSERACT = r"C:\Program Files\Tesseract-OCR\tesseract.exe"


def resolver_tesseract_cmd():
    """Devolve o caminho do executável a usar, ou ``None`` para deixar o
    ``pytesseract`` procurar ``tesseract`` no PATH."""
    do_ambiente = os.environ.get(ENV_TESSERACT_CMD, "").strip().strip('"')
    if do_ambiente and os.path.isfile(do_ambiente):
        return do_ambiente
    if os.path.exists(CAMINHO_PADRAO_TESSERACT):
        return CAMINHO_PADRAO_TESSERACT
    return None


def configurar_pytesseract(pytesseract_mod):
    """Aplica a resolução acima ao módulo ``pytesseract`` recebido. Sem
    caminho resolvido, não mexe em ``tesseract_cmd`` (fica o PATH)."""
    caminho = resolver_tesseract_cmd()
    if caminho:
        pytesseract_mod.pytesseract.tesseract_cmd = caminho
    return caminho


# ---------------------------------------------------------------------------
# Verificação de disponibilidade (aviso de "Tesseract não instalado")
# ---------------------------------------------------------------------------
#
# O Tesseract OCR NÃO vai no instalador do conversor: é instalado à parte.
# Sem ele (ou sem os idiomas que o app usa), PDFs escaneados saíam sem motivo
# claro — o OCR falhava em silêncio e a nota virava "PDF baseado em
# imagem/scan" ou, pior, faltando só o `eng`, um XML com valores ZERADOS
# (achado ao implementar este aviso, INFRATECH nº 2026000001150: o recorte do
# ISS retido é lido com o modelo `eng`). Daqui sai o diagnóstico único usado
# pela GUI (aviso ao abrir) e pelo extrator (falha clara na conversão).
# Idiomas que o app passa ao Tesseract (`lang='por'` em quase tudo; `lang='eng'`
# em recortes numéricos/e-mail — Feira de Santana, Juazeiro, Eldorado do Sul,
# Natal...). Faltando qualquer um, a leitura de nota escaneada não é confiável.
IDIOMAS_OCR: Tuple[str, ...] = ("por", "eng")
NOMES_IDIOMAS = {"por": "Português", "eng": "Inglês"}

# `--list-langs` é instantâneo, mas o primeiro arranque do executável pode
# demorar (antivírus inspecionando): folga generosa, sempre fora da thread da UI.
TIMEOUT_VERIFICACAO_S = 20

INSTRUCAO_INSTALACAO = (
    "PDFs digitais (com texto) são convertidos normalmente, mas PDFs "
    "escaneados (imagem) precisam do Tesseract OCR 5.x com os idiomas "
    "Português e Inglês, instalado em C:\\Program Files\\Tesseract-OCR, ou da "
    "variável de ambiente TESSERACT_CMD com o caminho do tesseract.exe."
)


@dataclass(frozen=True)
class StatusTesseract:
    """Resultado de `verificar_tesseract`.

    `disponivel`: o executável foi encontrado e respondeu ao `--list-langs`.
    `idiomas`: idiomas instalados (pasta tessdata). `erro`: detalhe técnico
    quando não respondeu (só para log)."""
    disponivel: bool
    caminho: Optional[str] = None
    idiomas: FrozenSet[str] = field(default_factory=frozenset)
    erro: Optional[str] = None

    @property
    def idiomas_faltando(self) -> Tuple[str, ...]:
        if not self.disponivel:
            return ()
        return tuple(i for i in IDIOMAS_OCR if i not in self.idiomas)

    @property
    def ok(self) -> bool:
        return self.disponivel and not self.idiomas_faltando


def _descrever_idiomas(codigos) -> str:
    return ", ".join(f"{NOMES_IDIOMAS.get(c, c)} ({c})" for c in codigos)


def texto_aviso_tesseract(status: StatusTesseract) -> Optional[str]:
    """Texto do aviso em português para o `status`, ou None se está tudo ok
    (Tesseract presente com `por` e `eng`)."""
    if status.ok:
        return None
    if not status.disponivel:
        return "Tesseract OCR não encontrado. " + INSTRUCAO_INSTALACAO
    faltando = status.idiomas_faltando
    plural = "os idiomas" if len(faltando) > 1 else "o idioma"
    return (
        f"Tesseract OCR encontrado, mas sem {plural} {_descrever_idiomas(faltando)}. "
        "PDFs digitais (com texto) são convertidos normalmente, mas PDFs "
        "escaneados (imagem) precisam dos idiomas Português (por) e Inglês (eng) "
        "instalados no Tesseract (arquivos por.traineddata e eng.traineddata "
        "na pasta tessdata do Tesseract OCR)."
    )


class TesseractIndisponivelError(RuntimeError):
    """PDF que precisa de OCR sem Tesseract utilizável (ausente ou sem os
    idiomas `por`/`eng`): a conversão desse PDF falha com mensagem clara em
    vez de gerar XML vazio ou com valores zerados (dado fiscal nunca é
    fabricado). `onde` diz por que o OCR era necessário."""

    def __init__(self, status: StatusTesseract, onde: str = ""):
        self.status = status
        motivo = texto_aviso_tesseract(status) or "Tesseract OCR indisponível."
        prefixo = f"{onde[0].upper()}{onde[1:]} precisa de OCR (PDF escaneado). " if onde else ""
        super().__init__(
            f"{prefixo}{motivo} Nenhum XML foi gerado para este PDF."
        )


def _executavel_para_verificar() -> Optional[str]:
    """Mesmo caminho que `configurar_pytesseract` usaria; sem caminho
    resolvido, o `tesseract` do PATH (o padrão do pytesseract)."""
    return resolver_tesseract_cmd() or shutil.which("tesseract")


def _listar_idiomas(caminho: str) -> FrozenSet[str]:
    """Roda `tesseract --list-langs` (sem janela de console no Windows).
    Levanta OSError/subprocess.SubprocessError se o executável não responder."""
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    proc = subprocess.run(
        [caminho, "--list-langs"], capture_output=True, text=True,
        encoding="utf-8", errors="replace",
        timeout=TIMEOUT_VERIFICACAO_S, creationflags=flags,
    )
    # Tesseract 5 lista no stdout; versões antigas usavam o stderr.
    saida = f"{proc.stdout}\n{proc.stderr}"
    if proc.returncode != 0 and "List of available languages" not in saida:
        raise subprocess.SubprocessError(
            f"'{caminho} --list-langs' terminou com código {proc.returncode}: {saida.strip()[:300]}")
    return frozenset(
        linha.strip() for linha in saida.splitlines()
        if linha.strip() and "List of available languages" not in linha
        and re.fullmatch(r"[A-Za-z0-9_\-]+", linha.strip())
    )


def _verificar_agora() -> StatusTesseract:
    caminho = _executavel_para_verificar()
    if not caminho:
        return StatusTesseract(disponivel=False)
    try:
        idiomas = _listar_idiomas(caminho)
    except (OSError, subprocess.SubprocessError) as ex:
        return StatusTesseract(disponivel=False, caminho=caminho, erro=str(ex) or type(ex).__name__)
    return StatusTesseract(disponivel=True, caminho=caminho, idiomas=idiomas)


_cache_status: Optional[StatusTesseract] = None
_trava_cache = threading.Lock()


def verificar_tesseract(forcar: bool = False) -> StatusTesseract:
    """Diagnóstico único do Tesseract: executável encontrado e respondendo,
    e quais idiomas estão instalados. Resultado em cache no processo (uma
    única chamada a `tesseract --list-langs`); `forcar=True` refaz.

    Pode levar alguns segundos na primeira vez: a GUI chama em segundo
    plano, nunca na thread da interface."""
    global _cache_status
    with _trava_cache:
        if _cache_status is None or forcar:
            _cache_status = _verificar_agora()
        return _cache_status


def limpar_cache_verificacao() -> None:
    global _cache_status
    with _trava_cache:
        _cache_status = None


_RE_IDIOMA_FALHOU = re.compile(r"Failed loading language '([^']+)'")


def status_do_erro_de_ocr(ex: BaseException) -> Optional[StatusTesseract]:
    """Traduz uma exceção do pytesseract em `StatusTesseract` quando ela
    significa "Tesseract indisponível": executável ausente
    (`TesseractNotFoundError`) ou idioma não instalado ("Failed loading
    language 'por'"). Qualquer outra falha de OCR devolve None (segue o
    tratamento de sempre de quem chamou)."""
    nome = type(ex).__name__
    texto = str(ex)
    if nome == "TesseractNotFoundError" or "tesseract is not installed" in texto:
        return StatusTesseract(disponivel=False, erro=texto)
    faltando = set(_RE_IDIOMA_FALHOU.findall(texto))
    if faltando:
        return StatusTesseract(disponivel=True, idiomas=frozenset(set(IDIOMAS_OCR) - faltando), erro=texto)
    return None
