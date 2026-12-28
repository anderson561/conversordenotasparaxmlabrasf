# -*- coding: utf-8 -*-
r"""Atualização automática que baixava, avisava "Reiniciando com a nova
versão..." e NUNCA reiniciava (relato do usuário, 28/12/2026).

Reproduzido com executáveis PyInstaller reais e um servidor local imitando a
API do GitHub. Três defeitos empilhados no script de troca da v1.13.0:

1. iniciado com `DETACHED_PROCESS` (sem console): o `tasklist` não escreve
   nada e `tasklist | find "<pid>"` trava para sempre — o script parava na
   primeira linha, sem trocar, sem relançar e sem registrar falha;
2. o `cmd` herdava como diretório de trabalho a própria pasta da instalação,
   e ninguém renomeia a pasta que é o diretório atual de outro processo;
3. os caminhos iam gravados dentro do .bat em ANSI, e o `cmd` lê em OEM:
   "ção" virava lixo.

Estes testes EXECUTAM o script de verdade (Windows) numa pasta temporária,
com o "aplicativo" sendo uma cópia do `pythonw.exe` que registra a própria
partida (via `sitecustomize`) — assim dá para provar que a versão nova foi
relançada, e com o ambiente limpo.
"""
import glob
import os
import shutil
import subprocess
import sys
import time
import zipfile

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.utils import auto_updater  # noqa: E402

so_windows = pytest.mark.skipif(os.name != "nt", reason="script .bat do Windows")


# ----------------------------------------------------------- texto do script
def test_script_e_ascii_puro_e_nao_carrega_caminho_nenhum():
    """Defeito 3: o texto é fixo e ASCII; caminho só por variável."""
    auto_updater.SCRIPT_TROCA.encode("ascii")
    assert ":\\" not in auto_updater.SCRIPT_TROCA


def test_script_nao_usa_pipe_nem_timeout():
    """Defeito 1: `tasklist | find` travava sem console e `timeout` exige
    console/stdin. A espera usa arquivo + findstr e `ping`."""
    s = auto_updater.SCRIPT_TROCA
    assert "|" not in s
    assert "timeout" not in s.lower()
    assert "ping -n" in s


def test_caminhos_so_entram_com_expansao_atrasada():
    """`%VAR%` seria reinterpretado (parênteses, &, ^); `!VAR!` não."""
    import re
    assert re.search(r"%NFSE_UPD_", auto_updater.SCRIPT_TROCA) is None
    assert "EnableDelayedExpansion" in auto_updater.SCRIPT_TROCA


def test_toda_saida_relanca_o_aplicativo():
    """Nunca silêncio: os desvios de falha terminam em `relancar`."""
    s = auto_updater.SCRIPT_TROCA
    for rotulo in (":zip_desistir", ":zip_desfazer", ":exe_desistir"):
        trecho = s.split(rotulo, 1)[1].split("\n:", 1)[0]
        assert "goto relancar" in trecho, rotulo
    assert 'start "" /D "!NFSE_UPD_DIR!" "!NFSE_UPD_EXE!"' in s


def test_variaveis_vazias_sao_omitidas():
    _, variaveis = auto_updater.montar_troca("exe", [1], "a", "b", r"C:\x\b.exe")
    assert "NFSE_UPD_ANTIGA" not in variaveis
    assert "NFSE_UPD_LIMPAR_DIR" not in variaveis


def test_modo_setup_roda_o_instalador_silencioso_na_mesma_pasta():
    script, variaveis = auto_updater.montar_troca(
        "setup", [1], r"C:\t\setup.exe", r"C:\apps\Conversor", r"C:\apps\Conversor\a.exe")
    setup = script.split(":modo_setup")[1].split(":sucesso")[0]
    assert 'start "" /wait "!NFSE_UPD_NOVO!" /SILENT /SUPPRESSMSGBOXES' in setup
    assert '/DIR="!NFSE_UPD_ATUAL!"' in setup
    assert '"!RC!"=="0"' in setup


# ---------------------------------------------------- como o script é iniciado
class _PopenFalso:
    chamadas = []

    def __init__(self, args, **kw):
        _PopenFalso.chamadas.append((args, kw))


def test_iniciar_troca_usa_console_oculto_e_cwd_fora_da_instalacao(tmp_path, monkeypatch):
    _PopenFalso.chamadas = []
    monkeypatch.setattr(subprocess, "Popen", _PopenFalso)
    monkeypatch.setenv("_PYI_ARCHIVE_FILE", r"C:\app\nfse_converter_gui.exe")
    monkeypatch.setenv("_PYI_PARENT_PROCESS_LEVEL", "1")
    monkeypatch.setenv("_MEIPASS2", r"C:\x")
    monkeypatch.chdir(tmp_path)  # como o app real: cwd na pasta da instalação

    script, variaveis = auto_updater.montar_troca(
        "zip", [1], "n", str(tmp_path), str(tmp_path / "a.exe"), tmp=str(tmp_path / "t"))
    os.makedirs(tmp_path / "t")
    auto_updater.iniciar_troca(script, variaveis, pid_ref=77)

    args, kw = _PopenFalso.chamadas[0]
    flags = kw["creationflags"]
    assert flags & subprocess.CREATE_NO_WINDOW
    assert not flags & subprocess.DETACHED_PROCESS
    assert kw["cwd"] == str(tmp_path / "t")
    assert args[:3] == ["cmd", "/d", "/c"]
    env = kw["env"]
    assert not [k for k in env if k.upper().startswith("_PYI_")]
    assert "_MEIPASS2" not in env
    assert env["PYINSTALLER_RESET_ENVIRONMENT"] == "1"
    assert env["NFSE_UPD_ATUAL"] == str(tmp_path)
    bat = tmp_path / "t" / "nfse_update_77.bat"
    assert bat.read_bytes() == auto_updater.SCRIPT_TROCA.replace("\n", "\r\n").encode("ascii")


def test_iniciar_troca_sem_permissao_de_breakaway_tenta_sem_a_flag(tmp_path, monkeypatch):
    tentativas = []

    def popen(args, **kw):
        tentativas.append(kw["creationflags"])
        if kw["creationflags"] & subprocess.CREATE_BREAKAWAY_FROM_JOB:
            raise PermissionError(5, "Acesso negado")
        return "ok"

    monkeypatch.setattr(subprocess, "Popen", popen)
    script, variaveis = auto_updater.montar_troca("zip", [1], "n", "a", r"C:\a\b.exe",
                                                  tmp=str(tmp_path))
    assert auto_updater.iniciar_troca(script, variaveis, pid_ref=5) == "ok"
    assert len(tentativas) == 2


# ------------------------------------------------- execução real do script
def _em_venv():
    return sys.prefix != sys.base_prefix


def _app_falso(pasta, marcador_dir, versao):
    """Monta em `pasta` um 'aplicativo': uma cópia do `pythonw.exe` chamada
    nfse_converter_gui.exe + um arquivo VERSAO. Ao ser executado ele grava
    `<marcador_dir>/lancado.txt` (ver `sitecustomize` no fixture).

    Num venv copia o lançador `Scripts/pythonw.exe` com o `pyvenv.cfg` ao
    lado (o Python da Microsoft Store não deixa copiar o executável base);
    fora de venv (CI) copia o `pythonw.exe` base e as DLLs dele."""
    os.makedirs(pasta, exist_ok=True)
    destino = os.path.join(pasta, "nfse_converter_gui.exe")
    if _em_venv():
        shutil.copy2(os.path.join(sys.prefix, "Scripts", "pythonw.exe"), destino)
        shutil.copy2(os.path.join(sys.prefix, "pyvenv.cfg"), pasta)
    else:
        base = os.path.dirname(sys.executable)
        pyw = os.path.join(base, "pythonw.exe")
        if not os.path.exists(pyw):
            pytest.skip("pythonw.exe não encontrado")
        shutil.copy2(pyw, destino)
        for dll in glob.glob(os.path.join(base, "python*.dll")) + glob.glob(
                os.path.join(base, "vcruntime*.dll")):
            shutil.copy2(dll, pasta)
    with open(os.path.join(pasta, "VERSAO"), "w", encoding="utf-8") as f:
        f.write(versao)


@pytest.fixture
def cenario(tmp_path, monkeypatch):
    """%TEMP% isolado, pasta de instalação com acento, parênteses e &, e o
    `sitecustomize` que registra a partida do app relançado."""
    tmp = tmp_path / "temp"
    tmp.mkdir()
    marcador = tmp_path / "marcador"
    marcador.mkdir()
    site = tmp_path / "site"
    site.mkdir()
    (site / "sitecustomize.py").write_text(
        "import os, sys\n"
        "d = os.path.dirname(sys.executable)\n"
        "v = open(os.path.join(d, 'VERSAO'), encoding='utf-8').read()\n"
        f"open(r'{marcador / 'lancado.txt'}', 'w', encoding='utf-8').write(\n"
        "    d + '\\n' + v + '\\n' + os.getcwd() + '\\n' +\n"
        "    ','.join(sorted(k for k in os.environ if k.upper().startswith('_PYI'))) + '\\n' +\n"
        "    os.environ.get('PYINSTALLER_RESET_ENVIRONMENT', ''))\n",
        encoding="utf-8")
    if not _em_venv():
        monkeypatch.setenv("PYTHONHOME", sys.base_prefix)
    monkeypatch.setenv("PYTHONPATH", str(site))
    monkeypatch.setenv("_PYI_ARCHIVE_FILE", "herdado-do-app-antigo")
    monkeypatch.setenv("_PYI_PARENT_PROCESS_LEVEL", "1")
    raiz = tmp_path / "Programas (x86) & ção"
    raiz.mkdir()
    return tmp, marcador, raiz


def _processo_que_some(segundos, cwd):
    """Faz o papel do app antigo: segura o próprio PID por alguns segundos,
    com o diretório de trabalho na pasta da instalação, e sai."""
    return subprocess.Popen([sys.executable, "-c", f"import time; time.sleep({segundos})"],
                            cwd=cwd, creationflags=subprocess.CREATE_NO_WINDOW)


def _espera(arquivo, limite=90):
    fim = time.time() + limite
    while time.time() < fim:
        if os.path.exists(arquivo) and os.path.getsize(arquivo) > 0:
            time.sleep(0.5)
            return True
        time.sleep(0.3)
    return False


def _log(tmp, ref):
    p = tmp / f"nfse_update_{ref}.log"
    return p.read_text(encoding="utf-8", errors="replace") if p.exists() else ""


@so_windows
def test_troca_de_pasta_de_verdade_espera_o_app_troca_e_relanca_a_nova(cenario, monkeypatch):
    tmp, marcador, raiz = cenario
    atual = raiz / "nfse_converter_gui"
    _app_falso(str(atual), marcador, "antiga")
    staging = raiz / ".nfse_update_teste"
    nova = staging / "nfse_converter_gui"
    _app_falso(str(nova), marcador, "nova")
    baixado = tmp / "nfse_update_1_novo.zip"
    baixado.write_bytes(b"zip")
    falha = tmp / "nfse_update_falhou.log"
    falha.write_text("relato antigo", encoding="utf-8")

    app = _processo_que_some(3, str(atual))
    monkeypatch.chdir(atual)  # o app real roda com cwd na própria pasta
    script, variaveis = auto_updater.montar_troca(
        "zip", [app.pid], str(nova), str(atual), str(atual / "nfse_converter_gui.exe"),
        antiga=f"{atual}.anterior_1", limpar_dir=str(staging), limpar_arq=str(baixado),
        tmp=str(tmp), pid_ref=1, falha_log=str(falha))
    auto_updater.iniciar_troca(script, variaveis, pid_ref=1)
    monkeypatch.chdir(tmp.parent)

    assert _espera(marcador / "lancado.txt"), "não relançou:\n" + _log(tmp, 1)
    pasta, versao, cwd, pyi, reset = (
        marcador / "lancado.txt").read_text(encoding="utf-8").split("\n")
    assert versao == "nova"
    assert os.path.normcase(pasta) == os.path.normcase(str(atual))
    assert os.path.normcase(cwd) == os.path.normcase(str(atual))
    assert pyi == "" and reset == "1"
    assert app.poll() is not None  # só trocou depois de o app sair
    assert (atual / "VERSAO").read_text(encoding="utf-8") == "nova"
    assert not (raiz / "nfse_converter_gui.anterior_1").exists()
    assert not staging.exists() and not baixado.exists()
    assert not falha.exists()
    log = _log(tmp, 1)
    assert "aplicativo encerrado" in log and "atualizacao concluida" in log
    assert "ção" in log  # caminho acentuado chegou inteiro
    time.sleep(1)
    assert not (tmp / "nfse_update_1.bat").exists()


@so_windows
def test_pasta_travada_relanca_a_versao_antiga_e_conta_o_motivo(cenario, monkeypatch):
    tmp, marcador, raiz = cenario
    atual = raiz / "nfse_converter_gui"
    _app_falso(str(atual), marcador, "antiga")
    nova = raiz / ".nfse_update_x" / "nfse_converter_gui"
    _app_falso(str(nova), marcador, "nova")
    falha = tmp / "nfse_update_falhou.log"

    # Outra "janela" do conversor segurando a pasta (cwd lá dentro).
    outra_janela = _processo_que_some(60, str(atual))
    try:
        script, variaveis = auto_updater.montar_troca(
            "zip", [999999], str(nova), str(atual), str(atual / "nfse_converter_gui.exe"),
            antiga=f"{atual}.anterior_2", tmp=str(tmp), pid_ref=2,
            falha_log=str(falha), tentativas=2)
        auto_updater.iniciar_troca(script, variaveis, pid_ref=2)
        assert _espera(marcador / "lancado.txt"), "não relançou:\n" + _log(tmp, 2)
    finally:
        outra_janela.kill()
    versao = (marcador / "lancado.txt").read_text(encoding="utf-8").split("\n")[1]
    assert versao == "antiga"
    motivo = falha.read_text(encoding="utf-8")
    assert "Nao foi possivel substituir a pasta" in motivo
    assert "apos 2 tentativas" in motivo
    assert (atual / "VERSAO").read_text(encoding="utf-8") == "antiga"


@so_windows
def test_troca_do_executavel_unico(cenario):
    tmp, marcador, raiz = cenario
    pasta = raiz / "app"
    _app_falso(str(pasta), marcador, "unica")
    novo_exe = tmp / "nfse_update_3_novo.exe"
    shutil.copy2(pasta / "nfse_converter_gui.exe", novo_exe)
    (pasta / "nfse_converter_gui.exe").write_bytes(b"velho")  # o exe 'antigo'
    script, variaveis = auto_updater.montar_troca(
        "exe", [999999], str(novo_exe), str(pasta / "nfse_converter_gui.exe"),
        str(pasta / "nfse_converter_gui.exe"), tmp=str(tmp), pid_ref=3,
        falha_log=str(tmp / "falhou.log"))
    auto_updater.iniciar_troca(script, variaveis, pid_ref=3)
    assert _espera(marcador / "lancado.txt"), "não relançou:\n" + _log(tmp, 3)
    assert not novo_exe.exists()
    assert (pasta / "nfse_converter_gui.exe").stat().st_size > 100


# ------------------------------------------------------------- extração
def _zip_ok(caminho):
    with zipfile.ZipFile(caminho, "w") as z:
        z.writestr("nfse_converter_gui/nfse_converter_gui.exe", "MZ")
        z.writestr("nfse_converter_gui/_internal/algo.dll", "x")


def test_extracao_fica_no_mesmo_disco_da_instalacao(tmp_path):
    """`move` de pasta não atravessa discos: a pasta nova é extraída ao lado
    da instalação (que pode estar em L:), não no %TEMP% de C:."""
    _zip_ok(tmp_path / "ok.zip")
    pasta = auto_updater.extrair_zip_para_temp(str(tmp_path / "ok.zip"),
                                               destino_base=str(tmp_path))
    staging = os.path.dirname(pasta)
    assert os.path.dirname(staging) == str(tmp_path)
    assert os.path.basename(staging).startswith(".nfse_update_")


def test_extracao_que_falha_nao_deixa_pasta_para_tras(tmp_path):
    with zipfile.ZipFile(tmp_path / "ruim.zip", "w") as z:
        z.writestr("outra/coisa.txt", "x")
    with pytest.raises(IOError):
        auto_updater.extrair_zip_para_temp(str(tmp_path / "ruim.zip"),
                                           destino_base=str(tmp_path))
    assert [n for n in os.listdir(tmp_path) if n.startswith(".nfse_update_")] == []


# ------------------------------------------------------------- faxina
def _envelhecer(caminho):
    os.utime(caminho, (1000000000, 1000000000))


def test_faxina_apaga_pastas_de_extracao_velhas(tmp_path, monkeypatch):
    """As 1919 pastas `nfse_update_*` em %TEMP%: a faxina só apagava arquivos."""
    monkeypatch.setattr(auto_updater.tempfile, "gettempdir", lambda: str(tmp_path))
    cheia = tmp_path / "nfse_update_abc123"
    (cheia / "nfse_converter_gui" / "_internal").mkdir(parents=True)
    (cheia / "nfse_converter_gui" / "nfse_converter_gui.exe").write_bytes(b"x" * 100)
    vazia = tmp_path / "nfse_update_vazia"
    vazia.mkdir()
    for p in (cheia, vazia):
        _envelhecer(p)
    assert auto_updater.limpar_restos_de_updates() >= 100
    assert not cheia.exists() and not vazia.exists()


def test_faxina_nao_apaga_pasta_com_prefixo_mas_conteudo_estranho(tmp_path, monkeypatch):
    monkeypatch.setattr(auto_updater.tempfile, "gettempdir", lambda: str(tmp_path))
    estranha = tmp_path / "nfse_update_de_outra_coisa"
    estranha.mkdir()
    (estranha / "documento.pdf").write_bytes(b"%PDF")
    _envelhecer(estranha)
    auto_updater.limpar_restos_de_updates()
    assert estranha.exists()


def test_faxina_preserva_relato_de_falha_e_pasta_recente(tmp_path, monkeypatch):
    monkeypatch.setattr(auto_updater.tempfile, "gettempdir", lambda: str(tmp_path))
    monkeypatch.setattr(auto_updater, "FALHA_LOG", str(tmp_path / "nfse_update_falhou.log"))
    relato = tmp_path / "nfse_update_falhou.log"
    relato.write_text("motivo", encoding="utf-8")
    _envelhecer(relato)
    recente = tmp_path / "nfse_update_agora"
    (recente / "nfse_converter_gui").mkdir(parents=True)
    auto_updater.limpar_restos_de_updates()
    assert relato.exists() and recente.exists()


def test_faxina_ao_lado_da_instalacao(tmp_path, monkeypatch):
    monkeypatch.setattr(auto_updater.tempfile, "gettempdir", lambda: str(tmp_path / "t"))
    (tmp_path / "t").mkdir()
    inst = tmp_path / "Conversor NFS-e"
    inst.mkdir()
    resto = tmp_path / ".nfse_update_k1"
    (resto / "nfse_converter_gui").mkdir(parents=True)
    _envelhecer(resto)
    vizinho = tmp_path / ".nfse_update_mas_de_outro"
    vizinho.mkdir()
    (vizinho / "x.txt").write_text("x")
    _envelhecer(vizinho)
    auto_updater.limpar_restos_de_updates(pasta_da_instalacao=str(inst))
    assert not resto.exists()
    assert vizinho.exists() and inst.exists()


# ------------------------------------------------- escolha do asset / teste
def _release():
    return {"assets": [{"name": n} for n in (
        "nfse_converter_gui.zip", "nfse_converter_gui.exe", "nfse_converter_setup.exe")]}


def test_instalado_pelo_instalador_atualiza_pelo_setup(tmp_path, monkeypatch):
    (tmp_path / "unins000.exe").write_bytes(b"MZ")
    monkeypatch.setattr(auto_updater, "is_onedir", lambda: True)
    monkeypatch.setattr(auto_updater, "pasta_do_app", lambda: str(tmp_path))
    asset, tipo = auto_updater.find_update_asset(_release())
    assert (asset["name"], tipo) == ("nfse_converter_setup.exe", "setup")


def test_pasta_sem_desinstalador_continua_pelo_zip(tmp_path, monkeypatch):
    monkeypatch.setattr(auto_updater, "is_onedir", lambda: True)
    monkeypatch.setattr(auto_updater, "pasta_do_app", lambda: str(tmp_path))
    asset, tipo = auto_updater.find_update_asset(_release())
    assert (asset["name"], tipo) == ("nfse_converter_gui.zip", "zip")


def test_onefile_nunca_pega_o_instalador_como_exe(monkeypatch):
    monkeypatch.setattr(auto_updater, "is_onedir", lambda: False)
    so_setup = {"assets": [{"name": "nfse_converter_setup.exe"}]}
    assert auto_updater.find_update_asset(so_setup) == (None, None)


def test_url_de_teste_so_vale_para_a_propria_maquina(monkeypatch):
    monkeypatch.setenv("NFSE_UPDATER_API_URL", "http://127.0.0.1:8765/releases/latest")
    assert auto_updater.url_api_release() == "http://127.0.0.1:8765/releases/latest"
    monkeypatch.setenv("NFSE_UPDATER_API_URL", "https://evil.example.com/releases/latest")
    assert auto_updater.url_api_release() == auto_updater.API_LATEST_RELEASE_URL
    monkeypatch.delenv("NFSE_UPDATER_API_URL")
    assert auto_updater.url_api_release() == auto_updater.API_LATEST_RELEASE_URL
