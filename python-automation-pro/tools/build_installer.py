# -*- coding: utf-8 -*-
"""Gera o instalador `nfse_converter_setup.exe` (Inno Setup 6) a partir da
build onedir da GUI (`dist/nfse_converter_gui/`).

A versão vem de `src/version.py` (APP_VERSION) — a mesma que o aplicativo e o
atualizador usam —, passada ao `installer/nfse_converter.iss` por
`/DAppVersion`. Chamado pelo `build.bat release`; também roda sozinho:

    .venv\\Scripts\\python.exe tools\\build_installer.py
        [--fonte DIR] [--saida DIR] [--versao X.Y.Z] [--iscc CAMINHO]

`--versao` existe só para builds de TESTE (ex.: um setup "antigo" para
exercitar o atualizador); o release usa sempre o APP_VERSION.
"""
import argparse
import hashlib
import os
import shutil
import subprocess
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)

from src.version import APP_VERSION  # noqa: E402

ISS = os.path.join(RAIZ, "installer", "nfse_converter.iss")
NOME_SETUP = "nfse_converter_setup.exe"


def achar_iscc(explicito=None):
    """ISCC.exe: o informado, o do PATH, ou as instalações padrão do Inno
    Setup 6 (por usuário em %LOCALAPPDATA%\\Programs, ou em Program Files)."""
    candidatos = [explicito, os.environ.get("ISCC"), shutil.which("ISCC")]
    for base in (os.environ.get("LOCALAPPDATA"), os.environ.get("ProgramFiles(x86)"),
                 os.environ.get("ProgramFiles")):
        if base:
            sub = "Programs" if base == os.environ.get("LOCALAPPDATA") else ""
            candidatos.append(os.path.join(base, sub, "Inno Setup 6", "ISCC.exe"))
    for c in candidatos:
        if c and os.path.isfile(c):
            return c
    return None


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--fonte", default=os.path.join(RAIZ, "dist", "nfse_converter_gui"))
    ap.add_argument("--saida", default=os.path.join(RAIZ, "dist"))
    ap.add_argument("--versao", default=APP_VERSION)
    ap.add_argument("--iscc")
    a = ap.parse_args(argv)

    fonte = os.path.abspath(a.fonte)
    saida = os.path.abspath(a.saida)
    if not os.path.isfile(os.path.join(fonte, "nfse_converter_gui.exe")):
        print(f"ERRO: {fonte} nao tem nfse_converter_gui.exe -- rode a build onedir antes.")
        return 1
    iscc = achar_iscc(a.iscc)
    if not iscc:
        print("ERRO: ISCC.exe (Inno Setup 6) nao encontrado. Instale o Inno Setup 6 "
              "ou passe --iscc / defina a variavel ISCC.")
        return 1
    os.makedirs(saida, exist_ok=True)
    cmd = [iscc, "/Q", f"/DAppVersion={a.versao}", f"/DSourceDir={fonte}",
           f"/DOutputDir={saida}", ISS]
    print("[*] " + " ".join(cmd))
    rc = subprocess.call(cmd)
    if rc != 0:
        print(f"ERRO: ISCC terminou com codigo {rc}")
        return rc
    setup = os.path.join(saida, NOME_SETUP)
    h = hashlib.sha256(open(setup, "rb").read()).hexdigest()
    print(f"{NOME_SETUP}: v{a.versao}, {os.path.getsize(setup) / 1048576:.1f} MB, sha256 {h}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
