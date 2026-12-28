# -*- coding: utf-8 -*-
"""Aviso de Tesseract OCR não instalado (ou sem os idiomas por/eng).

O Tesseract não vai no instalador: é instalado à parte. Antes deste aviso:
- sem o Tesseract, o OCR falhava em silêncio (`_ocr_page` engolia o
  `TesseractNotFoundError` e devolvia "") e o PDF escaneado virava "parece
  ser baseado em imagem/scan" (CLI com traceback) ou "IGNORADO" no lote;
- sem o idioma `eng`, a nota escaneada INFRATECH nº 2026000001150 saía com
  XML de valores ZERADOS (o recorte do ISS retido usa `eng`).

Nenhum teste aqui mexe no Tesseract instalado nem cria/executa binário falso:
a ausência é simulada apontando o executável para um caminho que não existe
(o próprio pytesseract levanta `TesseractNotFoundError`) ou com mock.
"""
import glob
import os
import re
import subprocess
import sys
import threading
from unittest import mock

import pymupdf
import pytesseract
import pytest

import src.utils.tesseract_config as tc
from src.extractors.pdf_extractor import SPPdfExtractor
from src.main import run_batch_conversion, run_conversion
from src.utils.tesseract_config import StatusTesseract, TesseractIndisponivelError

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CAMINHO_INEXISTENTE = r"C:\nao_existe_tesseract_teste\tesseract.exe"

TEXTO_AUSENTE = (
    "Tesseract OCR não encontrado. PDFs digitais (com texto) são convertidos "
    "normalmente, mas PDFs escaneados (imagem) precisam do Tesseract OCR 5.x com "
    "os idiomas Português e Inglês, instalado em C:\\Program Files\\Tesseract-OCR, "
    "ou da variável de ambiente TESSERACT_CMD com o caminho do tesseract.exe."
)


@pytest.fixture(autouse=True)
def _cache_limpo():
    tc.limpar_cache_verificacao()
    yield
    tc.limpar_cache_verificacao()


@pytest.fixture
def sem_tesseract(monkeypatch):
    """Tesseract "ausente": o caminho resolvido não existe e o pytesseract
    falha de verdade ao tentar executá-lo. O `tesseract_cmd` global do
    pytesseract é restaurado ao fim do teste."""
    monkeypatch.setattr(pytesseract.pytesseract, "tesseract_cmd", pytesseract.pytesseract.tesseract_cmd)
    monkeypatch.setattr(tc, "resolver_tesseract_cmd", lambda: CAMINHO_INEXISTENTE)
    monkeypatch.setattr(tc.shutil, "which", lambda nome: None)


# --------------------------------------------------------------- PDFs gerados

def _texto_nota_real() -> str:
    """Texto de nota real digital já coberta pelo projeto (fatura CPE,
    tests/test_cpe_layout.py) - mesmo recurso de test_pdf_protegido_senha."""
    fonte = open(os.path.join(RAIZ, "tests", "test_cpe_layout.py"), encoding="utf-8").read()
    bloco = re.search(r'mock_text = """(.*?)"""', fonte, re.S).group(1)
    return "\n".join(l.strip() for l in bloco.splitlines())


def _pagina_digital(doc):
    pagina = doc.new_page()
    y = 40
    for linha in _texto_nota_real().splitlines():
        pagina.insert_text((40, y), linha, fontsize=9)
        y += 12


def _pagina_escaneada(doc):
    """Página só com imagem (sem camada de texto), como um scan."""
    pagina = doc.new_page()
    pix = pymupdf.Pixmap(pymupdf.csRGB, pymupdf.IRect(0, 0, 60, 60), False)
    pix.set_rect(pix.irect, (255, 255, 255))
    pagina.insert_image(pymupdf.Rect(50, 50, 400, 400), pixmap=pix)


def _pdf(destino, *paginas) -> str:
    doc = pymupdf.open()
    for fazer in paginas:
        fazer(doc)
    if not paginas:
        doc.new_page()
    doc.save(destino)
    doc.close()
    return str(destino)


def _xmls(pasta):
    return sorted(os.path.basename(p) for p in glob.glob(os.path.join(str(pasta), "**", "*.xml"), recursive=True))


# ------------------------------------------------------------------ detecção

def test_deteccao_tesseract_ausente_caminho_inexistente(monkeypatch):
    monkeypatch.setenv("TESSERACT_CMD", CAMINHO_INEXISTENTE)
    monkeypatch.setattr(tc, "CAMINHO_PADRAO_TESSERACT", CAMINHO_INEXISTENTE)
    monkeypatch.setattr(tc.shutil, "which", lambda nome: None)
    chamado = mock.Mock()
    monkeypatch.setattr(tc, "_listar_idiomas", chamado)
    status = tc.verificar_tesseract()
    assert status.disponivel is False and not status.ok
    assert status.idiomas_faltando == ()
    chamado.assert_not_called()  # nada a executar
    assert tc.texto_aviso_tesseract(status) == TEXTO_AUSENTE


def test_deteccao_executavel_que_nao_responde(monkeypatch):
    monkeypatch.setattr(tc, "resolver_tesseract_cmd", lambda: CAMINHO_INEXISTENTE)
    monkeypatch.setattr(tc, "_listar_idiomas", mock.Mock(side_effect=FileNotFoundError("nao achou")))
    status = tc.verificar_tesseract()
    assert status.disponivel is False and status.caminho == CAMINHO_INEXISTENTE
    assert tc.texto_aviso_tesseract(status) == TEXTO_AUSENTE


def test_deteccao_tesseract_presente_com_idiomas(monkeypatch):
    monkeypatch.setattr(tc, "resolver_tesseract_cmd", lambda: r"C:\x\tesseract.exe")
    monkeypatch.setattr(tc, "_listar_idiomas", lambda caminho: frozenset({"por", "eng", "osd"}))
    status = tc.verificar_tesseract()
    assert status.ok and status.caminho == r"C:\x\tesseract.exe"
    assert tc.texto_aviso_tesseract(status) is None


def test_deteccao_usa_o_path_quando_nao_ha_caminho_resolvido(monkeypatch):
    monkeypatch.setattr(tc, "resolver_tesseract_cmd", lambda: None)
    monkeypatch.setattr(tc.shutil, "which", lambda nome: r"C:\path\tesseract.exe" if nome == "tesseract" else None)
    monkeypatch.setattr(tc, "_listar_idiomas", lambda caminho: frozenset({"por", "eng"}))
    assert tc.verificar_tesseract().caminho == r"C:\path\tesseract.exe"


@pytest.mark.parametrize("instalados, faltando, trecho", [
    ({"por"}, ("eng",), "sem o idioma Inglês (eng)"),
    ({"eng"}, ("por",), "sem o idioma Português (por)"),
    (set(), ("por", "eng"), "sem os idiomas Português (por), Inglês (eng)"),
])
def test_deteccao_idioma_faltando(monkeypatch, instalados, faltando, trecho):
    monkeypatch.setattr(tc, "resolver_tesseract_cmd", lambda: r"C:\x\tesseract.exe")
    monkeypatch.setattr(tc, "_listar_idiomas", lambda caminho: frozenset(instalados))
    status = tc.verificar_tesseract()
    assert status.disponivel and not status.ok
    assert status.idiomas_faltando == faltando
    aviso = tc.texto_aviso_tesseract(status)
    assert aviso.startswith(f"Tesseract OCR encontrado, mas {trecho}. ")
    assert "PDFs digitais (com texto) são convertidos normalmente" in aviso
    assert "por.traineddata e eng.traineddata" in aviso


def test_verificacao_fica_em_cache(monkeypatch):
    monkeypatch.setattr(tc, "resolver_tesseract_cmd", lambda: r"C:\x\tesseract.exe")
    listar = mock.Mock(return_value=frozenset({"por", "eng"}))
    monkeypatch.setattr(tc, "_listar_idiomas", listar)
    assert tc.verificar_tesseract() is tc.verificar_tesseract()
    assert listar.call_count == 1
    tc.verificar_tesseract(forcar=True)
    assert listar.call_count == 2


def test_listar_idiomas_le_a_saida_do_list_langs(monkeypatch):
    saida = 'List of available languages in "C:\\Program Files\\Tesseract-OCR/tessdata/" (3):\neng\nosd\npor\n'
    run = mock.Mock(return_value=subprocess.CompletedProcess([], 0, stdout=saida, stderr=""))
    monkeypatch.setattr(tc.subprocess, "run", run)
    assert tc._listar_idiomas(r"C:\x\tesseract.exe") == frozenset({"eng", "osd", "por"})
    args, kwargs = run.call_args
    assert args[0] == [r"C:\x\tesseract.exe", "--list-langs"]
    assert kwargs["timeout"] == tc.TIMEOUT_VERIFICACAO_S


def test_listar_idiomas_codigo_de_erro_sem_lista(monkeypatch):
    run = mock.Mock(return_value=subprocess.CompletedProcess([], 1, stdout="", stderr="falhou"))
    monkeypatch.setattr(tc.subprocess, "run", run)
    with pytest.raises(subprocess.SubprocessError):
        tc._listar_idiomas(r"C:\x\tesseract.exe")


@pytest.mark.skipif(not os.path.isfile(tc.CAMINHO_PADRAO_TESSERACT), reason="Tesseract não instalado nesta máquina")
def test_deteccao_real_com_o_tesseract_instalado(monkeypatch):
    monkeypatch.delenv("TESSERACT_CMD", raising=False)
    monkeypatch.delenv("TESSDATA_PREFIX", raising=False)
    status = tc.verificar_tesseract()
    assert status.ok, status
    assert tc.texto_aviso_tesseract(status) is None


def test_status_do_erro_de_ocr():
    ausente = tc.status_do_erro_de_ocr(pytesseract.TesseractNotFoundError())
    assert ausente is not None and not ausente.disponivel
    sem_por = tc.status_do_erro_de_ocr(pytesseract.TesseractError(
        1, "Error opening data file X/por.traineddata ... Failed loading language 'por' "
           "Tesseract couldn't load any languages!"))
    assert sem_por.disponivel and sem_por.idiomas_faltando == ("por",)
    assert tc.status_do_erro_de_ocr(RuntimeError("imagem corrompida")) is None


# ------------------------------------------------- conversão: falha clara

def test_pdf_escaneado_sem_tesseract_falha_clara_sem_xml(tmp_path, sem_tesseract):
    pdf = _pdf(tmp_path / "scan.pdf", _pagina_escaneada)
    with pytest.raises(TesseractIndisponivelError) as exc:
        run_conversion(pdf, str(tmp_path / "out" / "scan.xml"))
    msg = str(exc.value)
    assert msg == ("Este PDF não tem texto extraível e precisa de OCR (PDF escaneado). "
                   + TEXTO_AUSENTE + " Nenhum XML foi gerado para este PDF.")
    assert _xmls(tmp_path / "out") == []


def test_pagina_escaneada_em_pdf_misto_sem_tesseract(tmp_path, sem_tesseract):
    """Antes: a página escaneada era descartada calada e só a digital saía."""
    pdf = _pdf(tmp_path / "misto.pdf", _pagina_digital, _pagina_escaneada)
    with pytest.raises(TesseractIndisponivelError, match=r"^A página 2 \(sem texto extraível\) precisa de OCR"):
        run_conversion(pdf, str(tmp_path / "out" / "m.xml"))
    assert _xmls(tmp_path / "out") == []


def test_pdf_digital_com_verso_em_branco_converte_sem_tesseract(tmp_path, sem_tesseract):
    """Página em branco (sem imagem) não é scan: PDF digital continua
    convertendo normalmente sem o Tesseract."""
    pdf = _pdf(tmp_path / "dig.pdf", _pagina_digital, lambda d: d.new_page())
    run_conversion(pdf, str(tmp_path / "out" / "dig.xml"))
    assert len(_xmls(tmp_path / "out")) == 1


def test_idioma_por_faltando_falha_clara(tmp_path, monkeypatch):
    def _sem_por(*a, **k):
        raise pytesseract.TesseractError(1, "Error opening data file C:/t/por.traineddata Failed loading language 'por'")
    monkeypatch.setattr(pytesseract, "image_to_string", _sem_por)
    pdf = _pdf(tmp_path / "scan.pdf", _pagina_escaneada)
    with pytest.raises(TesseractIndisponivelError, match=r"sem o idioma Português \(por\)"):
        run_conversion(pdf, str(tmp_path / "out" / "s.xml"))
    assert _xmls(tmp_path / "out") == []


def _ocr_falso(texto):
    """Substitui `_ocr_page` por um OCR que "rodou de verdade" (marca a flag
    que o `_ocr_page` real marca) e devolve `texto`."""
    def _ocr(self, page_num):
        self._ocr_real_executado = True
        return texto
    return _ocr


def test_idioma_eng_faltando_falha_em_vez_de_xml_zerado(tmp_path, monkeypatch):
    monkeypatch.setattr(SPPdfExtractor, "_ocr_page", _ocr_falso(_texto_nota_real()))
    monkeypatch.setattr(tc, "verificar_tesseract",
                        lambda forcar=False: StatusTesseract(True, r"C:\x\tesseract.exe", frozenset({"por"})))
    pdf = _pdf(tmp_path / "scan.pdf", _pagina_escaneada)
    with pytest.raises(TesseractIndisponivelError, match=r"^Este PDF precisa de OCR .*sem o idioma Inglês \(eng\)"):
        run_conversion(pdf, str(tmp_path / "out" / "s.xml"))
    assert _xmls(tmp_path / "out") == []


def test_com_tesseract_completo_ocr_segue_igual(tmp_path, monkeypatch):
    monkeypatch.setattr(SPPdfExtractor, "_ocr_page", _ocr_falso(_texto_nota_real()))
    monkeypatch.setattr(tc, "verificar_tesseract",
                        lambda forcar=False: StatusTesseract(True, r"C:\x\tesseract.exe", frozenset({"por", "eng"})))
    pdf = _pdf(tmp_path / "scan.pdf", _pagina_escaneada)
    run_conversion(pdf, str(tmp_path / "out" / "s.xml"))
    assert len(_xmls(tmp_path / "out")) == 1


def test_lote_sem_tesseract_falha_so_o_escaneado(tmp_path, sem_tesseract):
    ent = tmp_path / "lote"
    ent.mkdir()
    _pdf(ent / "digital.pdf", _pagina_digital)
    _pdf(ent / "scan.pdf", _pagina_escaneada)
    msgs = []
    run_batch_conversion(str(ent), str(tmp_path / "out"), progress_callback=lambda p, m: msgs.append(m))
    assert len(_xmls(tmp_path / "out")) == 1
    assert any(m.startswith("[ERRO] scan.pdf: Este PDF não tem texto extraível e precisa de OCR")
               and "Tesseract OCR não encontrado" in m for m in msgs)
    assert msgs[-1].startswith("Concluído! 1 Notas convertidas | 0 PDFs Ignorados | 1 PDFs Falhos")


# ----------------------------------------------------------------------- CLI

_RUNNER = (
    "import sys, runpy; sys.path.insert(0, {raiz!r});"
    "import src.utils.tesseract_config as tc;"
    "tc.resolver_tesseract_cmd = lambda: {cmd!r};"
    "sys.argv = ['app.py'] + sys.argv[1:];"
    "runpy.run_path({app!r}, run_name='__main__')"
)


def _cli_sem_tesseract(*args):
    """Roda o app.py de verdade com o executável do Tesseract apontando para
    um caminho inexistente (hook de teste; o Tesseract real não é tocado)."""
    codigo = _RUNNER.format(raiz=RAIZ, cmd=CAMINHO_INEXISTENTE, app=os.path.join(RAIZ, "app.py"))
    return subprocess.run(
        [sys.executable, "-c", codigo, *args], cwd=RAIZ, capture_output=True, text=True,
        encoding="utf-8", errors="replace", env={**os.environ, "PYTHONIOENCODING": "utf-8"},
    )


def test_cli_pdf_escaneado_sem_tesseract_mensagem_em_stderr(tmp_path):
    pdf = _pdf(tmp_path / "scan.pdf", _pagina_escaneada)
    r = _cli_sem_tesseract("--input", pdf, "--output", str(tmp_path / "out" / "x.xml"))
    assert r.returncode == 1
    assert "Traceback" not in r.stderr
    assert r.stderr.strip() == (
        "[ERRO] Este PDF não tem texto extraível e precisa de OCR (PDF escaneado). "
        + TEXTO_AUSENTE + " Nenhum XML foi gerado para este PDF.")
    assert _xmls(tmp_path / "out") == []


def test_cli_batch_sem_tesseract_relatorio(tmp_path):
    ent = tmp_path / "lote"
    ent.mkdir()
    _pdf(ent / "digital.pdf", _pagina_digital)
    _pdf(ent / "scan.pdf", _pagina_escaneada)
    r = _cli_sem_tesseract("--batch", str(ent), "--output", str(tmp_path / "out"))
    assert r.returncode == 0  # mesmo padrão do PDF com senha no lote
    assert "[ERROR] Falha ao processar scan.pdf: Este PDF não tem texto extraível" in r.stdout
    assert "PDFs com Falha Total: 1" in r.stdout and "Notas Geradas (XMLs): 1" in r.stdout
    assert len(_xmls(tmp_path / "out")) == 1


def test_cli_pdf_digital_sem_tesseract_converte_igual(tmp_path):
    pdf = _pdf(tmp_path / "dig.pdf", _pagina_digital)
    sem = _cli_sem_tesseract("--input", pdf, "--output", str(tmp_path / "sem" / "x.xml"))
    assert sem.returncode == 0, sem.stderr
    com = subprocess.run(
        [sys.executable, os.path.join(RAIZ, "app.py"), "--input", pdf, "--output", str(tmp_path / "com" / "x.xml")],
        cwd=RAIZ, capture_output=True, text=True, encoding="utf-8", errors="replace",
        env={**os.environ, "PYTHONIOENCODING": "utf-8"})
    assert com.returncode == 0, com.stderr
    assert _xmls(tmp_path / "sem") == _xmls(tmp_path / "com") != []
    assert "Tesseract" not in sem.stderr + com.stderr


# ----------------------------------------------------------------------- GUI

def _controles(raiz):
    pilha, vistos = [raiz], []
    while pilha:
        c = pilha.pop()
        vistos.append(c)
        for attr in ("controls", "content"):
            filho = getattr(c, attr, None)
            if isinstance(filho, list):
                pilha.extend(filho)
            elif filho is not None and hasattr(filho, "_get_control_name"):
                pilha.append(filho)
    return vistos


def _abrir_gui(monkeypatch, status):
    """Monta `gui_app.main` sobre um Page falso, com a verificação do
    Tesseract devolvendo `status`, e espera as threads de abertura."""
    import flet as ft
    import gui_app
    monkeypatch.setattr(gui_app.auto_updater, "check_latest_release", lambda: None)
    monkeypatch.setattr(gui_app.auto_updater, "ler_falha_pendente", lambda: None)
    monkeypatch.setattr(gui_app.auto_updater, "limpar_restos_de_updates", lambda **k: None)
    monkeypatch.setattr(gui_app.tesseract_config, "verificar_tesseract", lambda forcar=False: status)
    threads = []
    original = threading.Thread

    def _thread(*a, **k):
        t = original(*a, **k)
        threads.append(t)
        return t
    monkeypatch.setattr(threading, "Thread", _thread)
    page = mock.MagicMock()
    page.overlay = []
    gui_app.main(page)
    for t in threads:
        t.join(timeout=30)
    todos = _controles(page.add.call_args[0][0])
    faixa = [c for c in todos if isinstance(c, ft.Container) and c.bgcolor == ft.colors.ORANGE_800]
    assert len(faixa) == 1
    texto = next(c for c in _controles(faixa[0].content) if isinstance(c, ft.Text))
    return faixa[0], texto


def test_gui_avisa_ao_abrir_sem_tesseract(monkeypatch):
    faixa, texto = _abrir_gui(monkeypatch, StatusTesseract(disponivel=False))
    assert faixa.visible is True
    assert texto.value == TEXTO_AUSENTE


def test_gui_avisa_idioma_faltando(monkeypatch):
    faixa, texto = _abrir_gui(monkeypatch, StatusTesseract(True, r"C:\x\tesseract.exe", frozenset({"por"})))
    assert faixa.visible is True
    assert texto.value.startswith("Tesseract OCR encontrado, mas sem o idioma Inglês (eng).")


def test_gui_sem_aviso_com_tesseract_completo(monkeypatch):
    faixa, texto = _abrir_gui(monkeypatch, StatusTesseract(True, r"C:\x\tesseract.exe", frozenset({"por", "eng"})))
    assert faixa.visible is False
    assert texto.value == ""
