"""Verificador e aplicador de atualização automática via GitHub Releases.

Estratégia escolhida pelo usuário em 2026-08-18: download e substituição
automática do aplicativo (não apenas notificar/linkar), com checagem
automática ao abrir o app + botão manual na GUI.

Pré-requisito operacional: cada tag publicada precisa virar um GitHub
Release "estável" (não draft, não pre-release) com os assets gerados pelo
build anexados — `GET /releases/latest` só enxerga Releases publicados, tags
sozinhas não aparecem aqui. Ver "Processo de Release" em
DOCUMENTACAO_CONVERSAO.md.

Caminhos de atualização (`find_update_asset`):

- **instalador** (`nfse_converter_setup.exe`, Inno Setup) — o PREFERIDO:
  sempre que o Release o traz, a instalação em pasta (onedir) é atualizada
  rodando o setup novo em modo silencioso por cima da pasta atual, tenha ela
  vindo do instalador ou do `.zip` descompactado à mão. Exceção: pasta solta
  num disco de rede (ver `find_update_asset`);
- **troca manual da pasta** (`.zip`) — só de RESERVA, quando o Release não
  traz o setup. Antivírus com análise de comportamento (ex.: Bitdefender
  "ATC.SuspiciousBehavior") podem barrar um script que renomeia a pasta de
  um programa e relança o executável dela — é o padrão de um malware;
- **executável único** (onefile, instalações até a v1.7.0) -> troca o `.exe`.

Em todos os casos um `.bat` roda DEPOIS que este processo termina (o Windows
trava o que está em execução): `SCRIPT_SETUP` (mínimo: espera, roda o setup,
relança) ou `SCRIPT_TROCA` (reserva). Ver as regras que esses scripts seguem
— cada uma delas veio de uma falha real.
"""
import hashlib
import os
import re
import shutil
import subprocess
import sys
import tempfile
from urllib.parse import urlparse

import requests

from src.version import APP_VERSION, GITHUB_OWNER, GITHUB_REPO

API_LATEST_RELEASE_URL = (
    f"https://api.github.com/repos/{GITHUB_OWNER}/{GITHUB_REPO}/releases/latest"
)
EXE_ASSET_NAME = "nfse_converter_gui.exe"
ZIP_ASSET_NAME = "nfse_converter_gui.zip"
SETUP_ASSET_NAME = "nfse_converter_setup.exe"
REQUEST_TIMEOUT = 10

# Variável de ambiente para TESTE de ponta a ponta: aponta a consulta do
# Release para um servidor local que imita a API do GitHub. Só é aceita se
# apontar para a própria máquina (127.0.0.1 / localhost / ::1) — não serve
# para desviar a atualização para outro servidor. Sem ela, nada muda.
ENV_API_URL_TESTE = "NFSE_UPDATER_API_URL"

# Arquivo deixado pelo script de troca quando a substituição NÃO deu certo. O
# app procura por ele ao abrir e mostra o motivo — antes a falha era
# silenciosa: o .bat relançava a versão ANTIGA e o usuário ficava achando que
# tinha atualizado (achado real 2026-09-11, update travado com o app aberto).
FALHA_LOG = os.path.join(tempfile.gettempdir(), "nfse_update_falhou.log")

# Prefixo de TUDO que o atualizador cria em %TEMP% (script, log, download,
# pasta de extração) — é por ele que a faxina reconhece o que é seu.
PREFIXO = "nfse_update_"
# Prefixo antigo dos downloads (até a v1.13.0), ainda limpo pela faxina.
PREFIXO_DOWNLOAD_ANTIGO = "nfse_converter_gui_new_"
# Pasta de extração do .zip criada AO LADO da instalação (mesmo disco).
PREFIXO_STAGING = ".nfse_update_"


def _parse_version(version_str):
    """'v1.3.0' ou '1.3.0' -> (1, 3, 0). Ignora sufixos não numéricos."""
    nums = re.findall(r'\d+', version_str or "")
    return tuple(int(n) for n in nums[:3]) if nums else (0, 0, 0)


def is_newer(remote_version, local_version=APP_VERSION):
    return _parse_version(remote_version) > _parse_version(local_version)


def url_api_release():
    """URL consultada por `check_latest_release`: a da API do GitHub, ou a de
    teste em `NFSE_UPDATER_API_URL` quando ela aponta para esta máquina."""
    teste = (os.environ.get(ENV_API_URL_TESTE) or "").strip()
    if teste:
        try:
            u = urlparse(teste)
            if u.scheme in ("http", "https") and u.hostname in (
                    "127.0.0.1", "localhost", "::1"):
                return teste
        except ValueError:
            pass
    return API_LATEST_RELEASE_URL


def check_latest_release():
    """Consulta o Release estável mais recente publicado no GitHub.

    Retorna um dict {"version", "assets", "url", "notes"} se houver uma
    versão mais nova que APP_VERSION, ou None quando já está atualizado,
    quando ainda não existe nenhum Release publicado (404) ou quando a
    consulta falha por qualquer motivo (rede indisponível, rate limit,
    resposta inesperada) — o chamador trata None como "nada a fazer" e
    nunca precisa capturar exceção desta função.
    """
    try:
        resp = requests.get(
            url_api_release(),
            timeout=REQUEST_TIMEOUT,
            headers={"Accept": "application/vnd.github+json"},
        )
        if resp.status_code == 404:
            return None
        resp.raise_for_status()
        data = resp.json()
    except (requests.RequestException, ValueError):
        return None

    tag = data.get("tag_name", "")
    if not tag or not is_newer(tag):
        return None

    return {
        "version": tag,
        "assets": data.get("assets", []),
        "url": data.get("html_url", ""),
        "notes": data.get("body", "") or "",
    }


def find_exe_asset(release, exe_name=EXE_ASSET_NAME):
    """Localiza o asset .exe ONEFILE do Release (match exato pelo nome; senão,
    primeiro .exe que não seja o instalador)."""
    assets = release.get("assets", [])
    for a in assets:
        if a.get("name") == exe_name:
            return a
    for a in assets:
        nome = a.get("name", "").lower()
        if nome.endswith(".exe") and "setup" not in nome:
            return a
    return None


def find_zip_asset(release, zip_name=ZIP_ASSET_NAME):
    """Localiza o asset .zip do Release — a build onedir empacotada."""
    assets = release.get("assets", [])
    for a in assets:
        if a.get("name") == zip_name:
            return a
    for a in assets:
        if a.get("name", "").lower().endswith(".zip"):
            return a
    return None


def find_setup_asset(release, setup_name=SETUP_ASSET_NAME):
    """Localiza o instalador (Inno Setup) no Release — só pelo nome exato."""
    for a in release.get("assets", []):
        if a.get("name") == setup_name:
            return a
    return None


def pasta_do_app():
    return os.path.dirname(os.path.abspath(sys.executable))


def instalado_pelo_instalador(pasta=None):
    """True quando a pasta do app foi criada pelo instalador: o Inno Setup
    deixa o desinstalador `unins000.exe` (`unins001.exe`, ...) dentro dela."""
    pasta = pasta or pasta_do_app()
    try:
        return any(re.fullmatch(r"unins\d{3}\.exe", n, re.IGNORECASE)
                   for n in os.listdir(pasta))
    except OSError:
        return False


def na_rede(pasta):
    """True quando `pasta` está num disco de rede: caminho UNC
    (`\\\\SRV01\\NORTE\\...`) ou letra mapeada (`L:` -> `GetDriveTypeW`
    devolve DRIVE_REMOTE). False fora do Windows e em qualquer falha."""
    caminho = os.path.abspath(pasta)
    if caminho.startswith(("\\\\", "//")):
        return True
    if os.name != "nt":
        return False
    raiz = os.path.splitdrive(caminho)[0]
    if not raiz:
        return False
    try:
        import ctypes
        DRIVE_REMOTE = 4
        return ctypes.windll.kernel32.GetDriveTypeW(raiz + "\\") == DRIVE_REMOTE
    except Exception:
        return False


def find_update_asset(release):
    """Escolhe QUAL asset baixar, conforme o formato desta instalação, e
    devolve `(asset, tipo)` com tipo em {"setup", "zip", "exe"} — ou
    `(None, None)`.

    **Pasta** (onedir) — o instalador é o caminho preferido:

    - Release com o setup -> `"setup"`, instalando por cima da pasta ATUAL
      (`/DIR=`), tenha ela vindo do instalador ou do `.zip`. O setup atualiza
      sem renomear a pasta, fecha o que estiver aberto e deixa atalho e
      desinstalador — e não depende de um script fazendo o que antivírus de
      comportamento confundem com malware (renomear a pasta de um programa e
      relançar o executável dela);
    - Release sem o setup -> `"zip"` (troca manual da pasta, a reserva).

    Exceção — pasta SOLTA (sem `unins000.exe`) num disco de rede (`L:` =
    `\\\\SRV01\\NORTE`): continua no `.zip`. O instalador é por usuário (o
    registro de desinstalação e os atalhos ficam só no perfil de quem
    atualizou, numa pasta que serve várias máquinas), o fechamento de
    aplicativos dele não enxerga o conversor aberto em OUTRA máquina, e a
    limpeza de `_internal\\` antes de copiar não é transacional: com DLLs
    presas por outra máquina sobraria meia pasta, quebrada para todos. A troca
    manual renomeia a pasta inteira de uma vez — ou troca tudo, ou nada muda
    e o motivo é registrado. Se a pasta de rede JÁ veio do instalador
    (alguém escolheu instalar lá), o setup continua sendo usado.

    **Executável único** (onefile) -> o `.exe`, nunca o setup: o instalador
    entrega uma PASTA (onedir), e a pasta de um `.exe` solto costuma ser a
    Área de Trabalho ou Downloads — instalar ali espalharia `_internal\\` e
    o desinstalador no meio dos arquivos do usuário, e instalar noutro lugar
    deixaria o `.exe` velho (e os atalhos para ele) abrindo a versão antiga.
    Sem o `.exe` no Release, nada é feito e a GUI orienta a baixar à mão.
    """
    if is_onedir():
        pasta = pasta_do_app()
        setup = find_setup_asset(release)
        if setup and (instalado_pelo_instalador(pasta) or not na_rede(pasta)):
            return setup, "setup"
        asset = find_zip_asset(release)
        if asset:
            return asset, "zip"
        # Instalação onedir e Release sem .zip: não dá para instalar um
        # onefile por cima de uma pasta. Melhor não fazer nada do que
        # bagunçar a instalação.
        return None, None

    asset = find_exe_asset(release)
    if asset:
        return asset, "exe"
    return None, None


def download_asset(asset, dest_path, progress_callback=None):
    """Baixa o asset para dest_path, chamando progress_callback(fracao_0_a_1)
    a cada bloco quando o tamanho total é conhecido. Levanta IOError se o
    download vier truncado."""
    url = asset["browser_download_url"]
    total = asset.get("size", 0)
    downloaded = 0
    with requests.get(url, stream=True, timeout=30) as resp:
        resp.raise_for_status()
        with open(dest_path, "wb") as f:
            for chunk in resp.iter_content(chunk_size=1024 * 256):
                if not chunk:
                    continue
                f.write(chunk)
                downloaded += len(chunk)
                if progress_callback and total:
                    progress_callback(downloaded / total)
    if total and downloaded != total:
        raise IOError(f"Download incompleto: {downloaded}/{total} bytes")
    return dest_path


class IntegridadeError(IOError):
    """O arquivo baixado não pode ser instalado porque sua integridade não foi
    confirmada (hash divergente ou Release sem hash publicado)."""


def sha256_esperado(asset):
    """Hash SHA-256 publicado pelo GitHub para o asset, em hex minúsculo, ou
    None se o asset não trouxer o campo `digest` no formato
    `sha256:<64 hex>`."""
    digest = (asset.get("digest") or "").strip()
    m = re.fullmatch(r"sha256:([0-9a-fA-F]{64})", digest)
    return m.group(1).lower() if m else None


def sha256_arquivo(caminho):
    h = hashlib.sha256()
    with open(caminho, "rb") as f:
        for bloco in iter(lambda: f.read(1024 * 1024), b""):
            h.update(bloco)
    return h.hexdigest()


def _orientacao_manual(release):
    url = release.get("url") or (
        f"https://github.com/{GITHUB_OWNER}/{GITHUB_REPO}/releases/latest")
    return f"Nada foi instalado. Baixe a nova versão manualmente em {url}"


def is_frozen():
    """True quando rodando como .exe empacotado (PyInstaller); False em dev
    (rodando via `python gui_app.py`), caso em que não há .exe para trocar."""
    return getattr(sys, "frozen", False)


def is_onedir():
    """True quando esta instalação é a build **onedir** (executável + pasta
    `_internal/` ao lado), False quando é **onefile** (executável único).

    Como distinguir: o PyInstaller expõe `sys._MEIPASS` apontando para onde os
    arquivos empacotados estão. Em onedir isso é o `_internal/` DENTRO da
    pasta do app, então `dirname(_MEIPASS) == dirname(executável)`. Em onefile
    é o `%TEMP%\\_MEIxxxxx` sorteado a cada partida, que não fica perto do
    executável nenhum.
    """
    if not is_frozen():
        return False
    mei = getattr(sys, "_MEIPASS", None)
    if not mei:
        return False
    return (os.path.normcase(os.path.dirname(os.path.abspath(mei)))
            == os.path.normcase(os.path.dirname(os.path.abspath(sys.executable))))


def _processos():
    """Lista `(pid, pid_pai, nome_do_exe)` de todos os processos, pelo
    snapshot Toolhelp32 da API do Windows via `ctypes` — sem dependência nova
    e sem abrir processo auxiliar (`psutil` não está instalado, `wmic` saiu do
    Windows 11 e `tasklist` não informa o pai). [] em qualquer falha e fora
    do Windows."""
    if os.name != "nt":
        return []
    try:
        import ctypes
        from ctypes import wintypes

        TH32CS_SNAPPROCESS = 0x00000002
        INVALID_HANDLE_VALUE = ctypes.c_void_p(-1).value

        class PROCESSENTRY32(ctypes.Structure):
            _fields_ = [
                ("dwSize", wintypes.DWORD),
                ("cntUsage", wintypes.DWORD),
                ("th32ProcessID", wintypes.DWORD),
                ("th32DefaultHeapID", ctypes.POINTER(ctypes.c_ulong)),
                ("th32ModuleID", wintypes.DWORD),
                ("cntThreads", wintypes.DWORD),
                ("th32ParentProcessID", wintypes.DWORD),
                ("pcPriClassBase", ctypes.c_long),
                ("dwFlags", wintypes.DWORD),
                ("szExeFile", ctypes.c_char * 260),
            ]

        k32 = ctypes.windll.kernel32
        k32.CreateToolhelp32Snapshot.restype = ctypes.c_void_p
        snapshot = k32.CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0)
        if snapshot in (None, INVALID_HANDLE_VALUE):
            return []
        snapshot = ctypes.c_void_p(snapshot)
        achados = []
        try:
            entrada = PROCESSENTRY32()
            entrada.dwSize = ctypes.sizeof(PROCESSENTRY32)
            ok = k32.Process32First(snapshot, ctypes.byref(entrada))
            while ok:
                achados.append((entrada.th32ProcessID,
                                entrada.th32ParentProcessID,
                                entrada.szExeFile.decode("mbcs", "replace")))
                ok = k32.Process32Next(snapshot, ctypes.byref(entrada))
        finally:
            k32.CloseHandle(snapshot)
        return achados
    except Exception:
        return []


def pids_filhos(pid_pai=None):
    """PIDs dos processos cujo pai é `pid_pai` (por padrão, este processo)."""
    alvo = os.getpid() if pid_pai is None else pid_pai
    return [pid for pid, pai, _ in _processos() if pai == alvo]


def pid_do_bootloader():
    """Em onefile o app são DOIS processos com o mesmo executável: o
    bootloader do PyInstaller (pai, que segura o .exe aberto e só sai depois
    de apagar o `_MEIxxxxx`) e o Python (este). A troca do .exe precisa
    esperar os dois. Devolve o PID do pai quando ele é o mesmo executável,
    senão None (onedir e desenvolvimento)."""
    meu = os.getpid()
    tabela = {pid: (pai, nome) for pid, pai, nome in _processos()}
    if meu not in tabela:
        return None
    pai = tabela[meu][0]
    if pai in tabela and tabela[pai][1].lower() == os.path.basename(
            sys.executable).lower():
        return pai
    return None


def encerrar_processos(pids):
    """Encerra os processos indicados (e os filhos deles) — na prática o
    `flet.exe`, que desenha a interface.

    Por que importa: em onefile o bootloader do PyInstaller apaga o
    `%TEMP%\\_MEIxxxxx` quando o app termina, mas o `flet.exe` roda DE DENTRO
    dessa pasta e mantém arquivos abertos; em onedir ele roda de dentro da
    pasta da instalação e impediria renomeá-la. Como a atualização encerra o
    processo com `os._exit(0)`, o filho sobreviveria.

    Recebe a lista PRONTA, colhida antes de o script de troca ser iniciado: o
    script também é filho deste processo e não pode ser derrubado junto.
    Melhor-esforço: falhar aqui não pode impedir a atualização de seguir.
    """
    for filho in pids:
        try:
            subprocess.run(
                ["taskkill", "/F", "/T", "/PID", str(filho)],
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                timeout=5,
                capture_output=True,
            )
        except Exception:
            pass


def encerrar_processos_filhos():
    """Encerra os filhos atuais deste processo (ver `encerrar_processos`)."""
    encerrar_processos(pids_filhos())


# ---------------------------------------------------------------------------
# Script de troca
# ---------------------------------------------------------------------------
#
# Diagnóstico de 2026-12-28 (reproduzido com executáveis reais, ver
# CHANGELOG): até a v1.13.0 a atualização baixava, mostrava "Reiniciando com
# a nova versão..." e NUNCA reiniciava. Três defeitos empilhados:
#
# 1. O .bat era iniciado com DETACHED_PROCESS (sem console). Nesse modo o
#    `tasklist` não escreve nada e o `tasklist | find "<pid>"` da espera
#    TRAVA para sempre (o `find` fica esperando um fim de arquivo que não
#    vem). O script nunca passava da primeira linha: não trocava, não
#    relançava, não registrava falha — e o `cmd`+`find` ficava pendurado até
#    o logoff. O `.bat` só sumia de %TEMP% porque a faxina o apagava 24 h
#    depois. `timeout` também não funciona sem console.
# 2. O `cmd` herdava o diretório de trabalho do app — a própria pasta da
#    instalação. Nenhum processo consegue renomear uma pasta que é o
#    diretório atual de outro, então o `move` da pasta falharia sempre.
# 3. Caminhos com acento (ou parênteses, `&`, `!`) eram gravados DENTRO do
#    .bat, em ANSI, e o `cmd` lê o .bat em OEM: "ção" virava lixo.
#
# Regras que este script segue por causa disso:
#
# - roda com console OCULTO (CREATE_NO_WINDOW), nunca DETACHED_PROCESS;
# - nenhum pipe: a saída do `tasklist` vai para arquivo e o `findstr` lê o
#   arquivo; espera com `ping` (não depende de console nem de stdin);
# - `cd` para %TEMP% antes de tudo (e o processo já nasce com cwd lá);
# - o texto é ASCII puro e FIXO: todo caminho chega por variável de ambiente
#   e só é usado como `!VAR!` (expansão atrasada, imune a `( ) & ^ %`) —
#   nunca passado como argumento de `call`, que reinterpretaria o texto;
# - cada passo vai para um log (`nfse_update_<pid>.log` em %TEMP%);
# - tudo tem limite (espera 120 s, 15 tentativas de troca) e TODA saída relança o
#   aplicativo — a versão nova se deu certo, a antiga com o motivo em
#   `nfse_update_falhou.log` se não deu. Nunca silêncio.
SCRIPT_TROCA = r"""@echo off
setlocal EnableExtensions EnableDelayedExpansion
chcp 65001 >nul 2>&1
cd /d "!NFSE_UPD_TMP!"
if not defined NFSE_UPD_TENTATIVAS set NFSE_UPD_TENTATIVAS=15
call :log "inicio"
>>"!NFSE_UPD_LOG!" echo   modo=!NFSE_UPD_MODO! pids=!NFSE_UPD_PIDS!
>>"!NFSE_UPD_LOG!" echo   atual=!NFSE_UPD_ATUAL!
>>"!NFSE_UPD_LOG!" echo   novo=!NFSE_UPD_NOVO!
>>"!NFSE_UPD_LOG!" echo   exe=!NFSE_UPD_EXE!
set ESPERA=0
:esperar
set VIVO=
for %%P in (!NFSE_UPD_PIDS!) do call :vivo %%P
if not defined VIVO goto livre
set /a ESPERA+=1
if !ESPERA! GEQ 120 goto livre_forcado
ping -n 2 127.0.0.1 >nul 2>&1
goto esperar
:livre_forcado
call :log "o processo !VIVO! nao encerrou em 120 s - seguindo assim mesmo"
:livre
call :log "aplicativo encerrado - esperou !ESPERA! ciclos"
if exist "!NFSE_UPD_TL!" del /f /q "!NFSE_UPD_TL!" >nul 2>&1
if /i "!NFSE_UPD_MODO!"=="zip" goto modo_zip
if /i "!NFSE_UPD_MODO!"=="exe" goto modo_exe
call :falha "Modo de atualizacao desconhecido."
goto relancar

:modo_zip
set T=0
:zip_renomear
set /a T+=1
move /Y "!NFSE_UPD_ATUAL!" "!NFSE_UPD_ANTIGA!" >nul 2>&1
if not errorlevel 1 goto zip_instalar
call :log "tentativa !T!: a pasta do aplicativo ainda esta em uso"
if !T! GEQ !NFSE_UPD_TENTATIVAS! goto zip_desistir
ping -n 3 127.0.0.1 >nul 2>&1
goto zip_renomear
:zip_desistir
call :falha "Nao foi possivel substituir a pasta do aplicativo apos !T! tentativas: algum arquivo dela continua em uso - outra janela do conversor aberta, ou o antivirus examinando a pasta."
goto relancar
:zip_instalar
call :log "pasta atual renomeada para a copia de seguranca"
move /Y "!NFSE_UPD_NOVO!" "!NFSE_UPD_ATUAL!" >nul 2>&1
if errorlevel 1 goto zip_desfazer
call :log "nova versao colocada na pasta"
rmdir /s /q "!NFSE_UPD_ANTIGA!" >nul 2>&1
if exist "!NFSE_UPD_ANTIGA!" call :log "aviso: a copia de seguranca nao foi apagada"
goto sucesso
:zip_desfazer
move /Y "!NFSE_UPD_ANTIGA!" "!NFSE_UPD_ATUAL!" >nul 2>&1
call :falha "A nova versao nao pode ser colocada na pasta do aplicativo; a versao anterior foi mantida."
goto relancar

:modo_exe
set T=0
:exe_trocar
set /a T+=1
move /Y "!NFSE_UPD_NOVO!" "!NFSE_UPD_ATUAL!" >nul 2>&1
if not errorlevel 1 goto sucesso
call :log "tentativa !T!: o executavel ainda esta em uso"
if !T! GEQ !NFSE_UPD_TENTATIVAS! goto exe_desistir
ping -n 3 127.0.0.1 >nul 2>&1
goto exe_trocar
:exe_desistir
call :falha "Nao foi possivel substituir o executavel apos !T! tentativas: ele continua em uso - outra janela do conversor aberta, ou o antivirus examinando o arquivo."
goto relancar

:sucesso
if exist "!NFSE_UPD_FALHA!" del /f /q "!NFSE_UPD_FALHA!" >nul 2>&1
call :log "atualizacao concluida - abrindo a nova versao"
goto lancar
:relancar
call :log "abrindo a versao que ficou instalada"
:lancar
if exist "!NFSE_UPD_EXE!" goto lancar_ok
call :falha "O executavel do aplicativo nao foi encontrado depois da atualizacao."
>>"!NFSE_UPD_FALHA!" echo Esperado em: !NFSE_UPD_EXE!
goto limpar
:lancar_ok
start "" /D "!NFSE_UPD_DIR!" "!NFSE_UPD_EXE!"
call :log "aplicativo relancado - codigo !errorlevel!"
:limpar
if defined NFSE_UPD_LIMPAR_DIR if exist "!NFSE_UPD_LIMPAR_DIR!" rmdir /s /q "!NFSE_UPD_LIMPAR_DIR!" >nul 2>&1
if defined NFSE_UPD_LIMPAR_ARQ if exist "!NFSE_UPD_LIMPAR_ARQ!" del /f /q "!NFSE_UPD_LIMPAR_ARQ!" >nul 2>&1
call :log "fim"
(goto) 2>nul & del /f /q "%~f0"
exit /b 0

:vivo
tasklist /FI "PID eq %1" /FO CSV /NH >"!NFSE_UPD_TL!" 2>nul
findstr /C:"\"%1\"" "!NFSE_UPD_TL!" >nul 2>&1
if not errorlevel 1 set VIVO=%1
exit /b 0

:log
>>"!NFSE_UPD_LOG!" echo %date% %time% %~1
exit /b 0

:falha
>"!NFSE_UPD_FALHA!" echo %~1
>>"!NFSE_UPD_FALHA!" echo Registro da tentativa: !NFSE_UPD_LOG!
call :log "FALHA: %~1"
exit /b 0
"""


# Script da rota PREFERIDA (instalador). Só o mínimo, para não parecer o que
# não é: espera o app sair, roda o setup silencioso por cima da pasta atual e
# relança o app — a versão nova se o setup terminou com código 0, a que
# ficou (o Inno Setup desfaz o que copiou quando aborta) se não, com o motivo
# em `nfse_update_falhou.log`. Nada de renomear pasta nem mover executável:
# quem mexe nos arquivos é o instalador. Mesmas regras do SCRIPT_TROCA
# (console oculto, sem pipe, cwd em %TEMP%, texto ASCII fixo com caminhos só
# em `!VAR!`, log de cada passo, espera limitada). O script não se apaga: o
# que sobra em %TEMP% (`nfse_update_*`) a faxina remove depois de 24 h.
SCRIPT_SETUP = r"""@echo off
setlocal EnableExtensions EnableDelayedExpansion
chcp 65001 >nul 2>&1
cd /d "!NFSE_UPD_TMP!"
call :log "inicio - atualizacao pelo instalador"
>>"!NFSE_UPD_LOG!" echo   pids=!NFSE_UPD_PIDS!
>>"!NFSE_UPD_LOG!" echo   instalador=!NFSE_UPD_NOVO!
>>"!NFSE_UPD_LOG!" echo   pasta=!NFSE_UPD_ATUAL!
set ESPERA=0
:esperar
set VIVO=
for %%P in (!NFSE_UPD_PIDS!) do call :vivo %%P
if not defined VIVO goto livre
set /a ESPERA+=1
if !ESPERA! GEQ 120 goto livre_forcado
ping -n 2 127.0.0.1 >nul 2>&1
goto esperar
:livre_forcado
call :log "o processo !VIVO! nao encerrou em 120 s - seguindo assim mesmo"
:livre
call :log "aplicativo encerrado - esperou !ESPERA! ciclos"
if exist "!NFSE_UPD_TL!" del /f /q "!NFSE_UPD_TL!" >nul 2>&1
call :log "executando o instalador"
start "" /wait "!NFSE_UPD_NOVO!" /SILENT /SUPPRESSMSGBOXES /NORESTART /CLOSEAPPLICATIONS /SP- /DIR="!NFSE_UPD_ATUAL!" /LOG="!NFSE_UPD_SETUP_LOG!"
set RC=!errorlevel!
call :log "instalador terminou com codigo !RC!"
if "!RC!"=="0" goto sucesso
call :falha "O instalador da nova versao terminou com erro - codigo !RC!. A versao anterior continua instalada."
>>"!NFSE_UPD_FALHA!" echo Log do instalador: !NFSE_UPD_SETUP_LOG!
call :log "abrindo a versao que ficou instalada"
goto lancar
:sucesso
if exist "!NFSE_UPD_FALHA!" del /f /q "!NFSE_UPD_FALHA!" >nul 2>&1
call :log "atualizacao concluida - abrindo a nova versao"
:lancar
if exist "!NFSE_UPD_EXE!" goto lancar_ok
call :falha "O executavel do aplicativo nao foi encontrado depois da atualizacao."
>>"!NFSE_UPD_FALHA!" echo Esperado em: !NFSE_UPD_EXE!
goto limpar
:lancar_ok
start "" /D "!NFSE_UPD_DIR!" "!NFSE_UPD_EXE!"
call :log "aplicativo relancado - codigo !errorlevel!"
:limpar
if defined NFSE_UPD_LIMPAR_ARQ if exist "!NFSE_UPD_LIMPAR_ARQ!" del /f /q "!NFSE_UPD_LIMPAR_ARQ!" >nul 2>&1
call :log "fim"
exit /b 0

:vivo
tasklist /FI "PID eq %1" /FO CSV /NH >"!NFSE_UPD_TL!" 2>nul
findstr /C:"\"%1\"" "!NFSE_UPD_TL!" >nul 2>&1
if not errorlevel 1 set VIVO=%1
exit /b 0

:log
>>"!NFSE_UPD_LOG!" echo %date% %time% %~1
exit /b 0

:falha
>"!NFSE_UPD_FALHA!" echo %~1
>>"!NFSE_UPD_FALHA!" echo Registro da tentativa: !NFSE_UPD_LOG!
call :log "FALHA: %~1"
exit /b 0
"""


def _ambiente_limpo():
    """Ambiente para o script de troca e para tudo que ele inicia (inclusive a
    versão nova do app): o deste processo SEM as variáveis internas do
    bootloader do PyInstaller (`_PYI_*`, `_MEIPASS2`). Herdadas, elas fazem um
    executável PyInstaller recém-lançado se achar subprocesso do antigo; o
    próprio PyInstaller documenta `PYINSTALLER_RESET_ENVIRONMENT=1` para
    "relançar o aplicativo como instância nova"."""
    env = {k: v for k, v in os.environ.items()
           if not (k.upper().startswith("_PYI_") or k.upper() == "_MEIPASS2")}
    env["PYINSTALLER_RESET_ENVIRONMENT"] = "1"
    return env


def montar_troca(modo, pids, novo, atual, exe, *, antiga="", limpar_dir="",
                 limpar_arq="", tmp=None, pid_ref=None, falha_log=None,
                 tentativas=15):
    """Monta a troca sem executar nada: devolve `(script, variaveis)`.

    `modo` em {"zip", "exe", "setup"}; `pids` os processos a esperar;
    `novo` = pasta nova (zip) / .exe novo (exe) / instalador (setup);
    `atual` = pasta da instalação (zip/setup) ou o .exe atual (exe);
    `exe` = o executável a relançar no fim. O script é `SCRIPT_SETUP` no
    modo "setup" e `SCRIPT_TROCA` nos demais (texto fixo, ASCII); tudo que
    varia vai nas variáveis de ambiente.
    Variáveis vazias são omitidas (no `cmd` elas contariam como definidas).
    """
    tmp = tmp or tempfile.gettempdir()
    ref = pid_ref if pid_ref is not None else (pids[0] if pids else os.getpid())
    variaveis = {
        "NFSE_UPD_MODO": modo,
        "NFSE_UPD_PIDS": " ".join(str(p) for p in pids),
        "NFSE_UPD_TMP": tmp,
        "NFSE_UPD_LOG": os.path.join(tmp, f"{PREFIXO}{ref}.log"),
        "NFSE_UPD_TL": os.path.join(tmp, f"{PREFIXO}{ref}.tasklist.txt"),
        "NFSE_UPD_FALHA": falha_log or FALHA_LOG,
        "NFSE_UPD_NOVO": novo,
        "NFSE_UPD_ATUAL": atual,
        "NFSE_UPD_ANTIGA": antiga,
        "NFSE_UPD_EXE": exe,
        "NFSE_UPD_DIR": os.path.dirname(exe),
        "NFSE_UPD_SETUP_LOG": os.path.join(tmp, f"{PREFIXO}{ref}.setup.log"),
        "NFSE_UPD_LIMPAR_DIR": limpar_dir,
        "NFSE_UPD_LIMPAR_ARQ": limpar_arq,
        "NFSE_UPD_TENTATIVAS": str(tentativas),
    }
    script = SCRIPT_SETUP if modo == "setup" else SCRIPT_TROCA
    return script, {k: v for k, v in variaveis.items() if v}


def iniciar_troca(script, variaveis, pid_ref=None):
    """Grava o script em %TEMP% e o inicia em segundo plano, desvinculado
    deste processo, e devolve o `Popen`.

    - `CREATE_NO_WINDOW`: console oculto. NÃO `DETACHED_PROCESS` (sem console
      o `tasklist` não escreve nada e a espera travava — ver SCRIPT_TROCA);
    - `CREATE_NEW_PROCESS_GROUP`: um Ctrl+C/encerramento do grupo do app não
      chega ao script;
    - `CREATE_BREAKAWAY_FROM_JOB` quando permitido: se quem abriu o app o pôs
      num Job que mata os filhos ao fechar, o script sai dele;
    - `cwd` = %TEMP%: nunca a pasta da instalação, que o script vai renomear;
    - `cmd /d`: ignora AutoRun configurado no registro.
    """
    tmp = variaveis.get("NFSE_UPD_TMP") or tempfile.gettempdir()
    ref = pid_ref if pid_ref is not None else os.getpid()
    bat_path = os.path.join(tmp, f"{PREFIXO}{ref}.bat")
    with open(bat_path, "w", encoding="ascii", newline="\r\n") as f:
        f.write(script)
    env = _ambiente_limpo()
    env.update(variaveis)
    base = (getattr(subprocess, "CREATE_NO_WINDOW", 0)
            | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0))
    breakaway = getattr(subprocess, "CREATE_BREAKAWAY_FROM_JOB", 0)
    args = ["cmd", "/d", "/c", bat_path]
    kwargs = dict(cwd=tmp, env=env, close_fds=True,
                  stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                  stderr=subprocess.DEVNULL)
    try:
        return subprocess.Popen(args, creationflags=base | breakaway, **kwargs)
    except OSError:
        if not breakaway:
            raise
        # Job sem permissão de "breakaway": inicia sem a flag.
        return subprocess.Popen(args, creationflags=base, **kwargs)


def ler_falha_pendente():
    """Devolve o texto do último fracasso de atualização (e apaga o arquivo),
    ou None. Chamado pela GUI ao abrir."""
    try:
        if not os.path.exists(FALHA_LOG):
            return None
        with open(FALHA_LOG, "r", encoding="utf-8", errors="replace") as f:
            texto = f.read().strip()
        os.remove(FALHA_LOG)
        return texto or None
    except OSError:
        return None


def extrair_zip_para_temp(zip_path, destino_base=None):
    """Descompacta o .zip do Release e devolve o caminho da pasta
    `nfse_converter_gui/` de dentro dele.

    `destino_base`: onde criar a pasta de extração. A atualização passa a
    pasta-mãe da instalação, para a pasta nova ficar no MESMO disco que a
    atual — `move` de pasta não atravessa discos (instalação em `L:`, %TEMP%
    em `C:`). Sem ele, ou se não der para escrever lá, usa %TEMP%.

    O zip é gerado por `tools/empacota_release.py` com essa pasta na raiz.
    Levanta IOError se o conteúdo não tiver o formato esperado — melhor
    abortar do que instalar uma pasta que não é o aplicativo — e, nesse caso,
    apaga o que extraiu (antes a pasta ficava para trás em %TEMP%).
    """
    import zipfile

    destino = None
    if destino_base:
        try:
            destino = tempfile.mkdtemp(prefix=PREFIXO_STAGING, dir=destino_base)
        except OSError:
            destino = None
    if destino is None:
        destino = tempfile.mkdtemp(prefix=PREFIXO)
    try:
        with zipfile.ZipFile(zip_path) as z:
            z.extractall(destino)
        pasta = os.path.join(destino, "nfse_converter_gui")
        if not os.path.isdir(pasta):
            raise IOError("O .zip não contém a pasta 'nfse_converter_gui/' na raiz.")
        if not os.path.exists(os.path.join(pasta, EXE_ASSET_NAME)):
            raise IOError(f"O .zip não contém '{EXE_ASSET_NAME}' dentro da pasta.")
    except Exception:
        shutil.rmtree(destino, ignore_errors=True)
        raise
    return pasta


def apply_update_and_restart(baixado, tipo="exe"):
    """Instala a versão baixada e reinicia o app.

    `tipo="setup"` -> executa o instalador novo em modo silencioso;
    `tipo="zip"`   -> instalação onedir: troca a PASTA inteira do aplicativo;
    `tipo="exe"`   -> instalação onefile: troca o executável único.

    Ordem importa: (1) prepara tudo que pode falhar (extração do zip); (2)
    anota os filhos (o `flet.exe`); (3) inicia o script de troca — se isso
    falhar a exceção sobe e o app continua aberto, com a mensagem na tela;
    (4) só então derruba os filhos anotados e sai por `os._exit`, para soltar
    os arquivos na hora sem passar por finally/atexit (que poderiam travar em
    cleanup da UI).
    """
    if not is_frozen():
        raise RuntimeError(
            "apply_update_and_restart só é válido rodando como .exe empacotado"
        )

    pid = os.getpid()
    pids = [pid]
    exe_atual = os.path.abspath(sys.executable)
    pasta_atual = os.path.dirname(exe_atual)

    if tipo == "zip":
        nova_pasta = extrair_zip_para_temp(
            baixado, destino_base=os.path.dirname(pasta_atual))
        script, variaveis = montar_troca(
            "zip", pids, nova_pasta, pasta_atual, exe_atual,
            antiga=f"{pasta_atual}.anterior_{pid}",
            limpar_dir=os.path.dirname(nova_pasta), limpar_arq=baixado)
    elif tipo == "setup":
        script, variaveis = montar_troca(
            "setup", pids, baixado, pasta_atual, exe_atual, limpar_arq=baixado)
    else:
        pai = pid_do_bootloader()
        if pai:
            pids.append(pai)
        script, variaveis = montar_troca("exe", pids, baixado, exe_atual, exe_atual)

    filhos = pids_filhos()
    iniciar_troca(script, variaveis, pid_ref=pid)
    encerrar_processos(filhos)
    os._exit(0)


def download_update_to_temp(release, progress_callback=None):
    """Baixa o asset adequado a ESTA instalação (ver `find_update_asset`) para
    um arquivo temporário. Devolve `(caminho, tipo)`, ou `(None, None)` se o
    Release não tiver um asset compatível.

    Integridade (falha segura): o arquivo só é devolvido para instalação se
    o SHA-256 dele bater com o `digest` ("sha256:<hex>") que a API do GitHub
    publica para o asset. Asset sem `digest` -> nem baixa; hash divergente ->
    apaga o arquivo baixado. Nos dois casos levanta `IntegridadeError`, com a
    orientação de baixar manualmente pela página do Release.
    """
    asset, tipo = find_update_asset(release)
    if not asset:
        return None, None
    nome = asset.get("name", "")
    esperado = sha256_esperado(asset)
    if not esperado:
        raise IntegridadeError(
            f"Atualização cancelada: o Release não publica o hash SHA-256 do "
            f"arquivo '{nome}', então a integridade do download não pode ser "
            f"verificada. {_orientacao_manual(release)}"
        )
    sufixo = {"zip": "zip", "setup": "setup.exe"}.get(tipo, "exe")
    dest = os.path.join(
        tempfile.gettempdir(), f"{PREFIXO}{os.getpid()}_novo.{sufixo}"
    )
    download_asset(asset, dest, progress_callback=progress_callback)
    obtido = sha256_arquivo(dest)
    if obtido != esperado:
        try:
            os.remove(dest)
        except OSError:
            pass
        raise IntegridadeError(
            f"Atualização cancelada: o arquivo baixado '{nome}' não confere "
            f"com o hash SHA-256 publicado no Release (esperado {esperado}, "
            f"obtido {obtido}) e foi apagado. {_orientacao_manual(release)}"
        )
    return dest, tipo


def _eh_pasta_de_extracao(caminho):
    """Pasta de extração do atualizador: vazia (a troca já levou a versão
    nova embora) ou contendo SÓ a pasta `nfse_converter_gui/`."""
    try:
        conteudo = os.listdir(caminho)
    except OSError:
        return False
    return all(n == "nfse_converter_gui" and
               os.path.isdir(os.path.join(caminho, n)) for n in conteudo)


def _tamanho(caminho):
    if os.path.isfile(caminho):
        return os.path.getsize(caminho)
    total = 0
    for base, _dirs, arquivos in os.walk(caminho):
        for n in arquivos:
            try:
                total += os.path.getsize(os.path.join(base, n))
            except OSError:
                pass
    return total


def limpar_restos_de_updates(idade_minima_horas=24, pasta_da_instalacao=None):
    """Remove restos de atualizações anteriores e devolve quantos bytes
    foram liberados. Melhor-esforço, nunca levanta.

    Em %TEMP%: arquivos com o NOSSO prefixo (`nfse_update_*` — scripts, logs,
    downloads; `nfse_converter_gui_new_*` — downloads até a v1.13.0) e as
    PASTAS `nfse_update_*` de extração do .zip, desde que tenham a cara de
    uma (vazias ou só com `nfse_converter_gui/` dentro). Até a v1.13.0 só
    arquivos eram apagados e cada extração — inclusive as dos testes
    automatizados, que gravavam no %TEMP% de verdade — deixava uma pasta para
    trás: 1919 delas nesta máquina em 28/12/2026.

    Ao lado da instalação (`pasta_da_instalacao`, quando informada): pastas
    de extração `.nfse_update_*` com a mesma cara.

    Só mexe no que é mais velho que `idade_minima_horas`, para nunca esbarrar
    numa atualização em andamento. As pastas `_MEI*` do PyInstaller não são
    tocadas: podem ser de qualquer aplicativo empacotado.
    """
    import time

    limite = time.time() - idade_minima_horas * 3600
    liberados = 0

    def _remover(caminho):
        nonlocal liberados
        try:
            if os.path.getmtime(caminho) > limite:
                return
            tamanho = _tamanho(caminho)
            if os.path.isdir(caminho):
                shutil.rmtree(caminho)
            else:
                os.remove(caminho)
            liberados += tamanho
        except OSError:
            pass

    tmp = tempfile.gettempdir()
    try:
        nomes = os.listdir(tmp)
    except OSError:
        nomes = []
    for nome in nomes:
        caminho = os.path.join(tmp, nome)
        if nome.lower() == os.path.basename(FALHA_LOG).lower():
            continue  # relato pendente: a GUI apaga depois de mostrar
        if nome.startswith(PREFIXO_DOWNLOAD_ANTIGO) and os.path.isfile(caminho):
            _remover(caminho)
        elif nome.startswith(PREFIXO):
            if os.path.isfile(caminho):
                _remover(caminho)
            elif os.path.isdir(caminho) and _eh_pasta_de_extracao(caminho):
                _remover(caminho)

    if pasta_da_instalacao:
        mae = os.path.dirname(os.path.abspath(pasta_da_instalacao))
        try:
            vizinhos = os.listdir(mae)
        except OSError:
            vizinhos = []
        for nome in vizinhos:
            caminho = os.path.join(mae, nome)
            if (nome.startswith(PREFIXO_STAGING) and os.path.isdir(caminho)
                    and _eh_pasta_de_extracao(caminho)):
                _remover(caminho)
    return liberados
