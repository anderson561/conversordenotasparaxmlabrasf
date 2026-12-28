# -*- coding: utf-8 -*-
"""Instalador Inno Setup (installer/nfse_converter.iss): contrato com o
atualizador automático. O setup em si é compilado e exercitado de ponta a
ponta no procedimento de release (ver DOCUMENTACAO_CONVERSAO.md)."""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.utils import auto_updater  # noqa: E402
from src.version import APP_VERSION  # noqa: E402

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ISS = open(os.path.join(RAIZ, "installer", "nfse_converter.iss"), encoding="utf-8").read()


def _diretiva(nome):
    m = re.search(rf"^{nome}=(.*)$", ISS, re.MULTILINE)
    return m.group(1).strip() if m else None


def test_instala_por_usuario_sem_administrador():
    """Sem UAC: é o que deixa o atualizador trocar os arquivos sozinho."""
    assert _diretiva("PrivilegesRequired") == "lowest"
    assert _diretiva("PrivilegesRequiredOverridesAllowed") is None
    assert _diretiva("DefaultDirName").startswith("{autopf}")


def test_appid_fixo_para_atualizar_por_cima():
    assert _diretiva("AppId") == "{{5704F113-3CA2-442B-82CC-FBD95B6CD612}"


def test_nome_do_setup_e_o_que_o_atualizador_procura():
    assert _diretiva("OutputBaseFilename") + ".exe" == auto_updater.SETUP_ASSET_NAME


def test_executavel_instalado_e_o_do_aplicativo():
    assert f'#define AppExe "{auto_updater.EXE_ASSET_NAME}"' in ISS


def test_versao_vem_de_fora_nunca_fixa_no_iss():
    """Fonte única: src/version.py, passada por tools/build_installer.py."""
    assert "#error" in ISS and "AppVersion={#AppVersion}" in ISS
    assert APP_VERSION not in ISS


def test_modo_silencioso_nao_abre_o_app():
    """Quem relança na atualização é o script de troca (que também registra
    falha); o setup abrir o app junto daria duas janelas."""
    run = ISS.split("[Run]")[1]
    assert "skipifsilent" in run


def test_portugues_e_fechamento_de_aplicativos():
    assert "BrazilianPortuguese.isl" in ISS
    assert _diretiva("CloseApplications") == "yes"


def test_build_installer_usa_a_versao_do_app_por_padrao():
    import tools.build_installer as b
    assert b.APP_VERSION == APP_VERSION
    assert b.NOME_SETUP == auto_updater.SETUP_ASSET_NAME
