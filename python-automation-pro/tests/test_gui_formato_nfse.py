# -*- coding: utf-8 -*-
"""Diálogo "Formato do XML das NFS-e" (ABRASF x CONJUNTO DE DADOS) aberto ao
clicar em "Iniciar Conversão" na GUI - lógica pura (sem Flet), em
`src/gui_selecao.py`."""
from src.gui_selecao import (
    ALTURA_DIALOGO_FORMATO_NFSE, OPCOES_FORMATO_NFSE, deve_perguntar_formato_nfse,
)
from src.main import NFSE_FORMATOS


def test_dialogo_so_para_nfse():
    assert deve_perguntar_formato_nfse("abrasf") is True
    for outro in ("nfe", "cteos", "contrato_locacao"):
        assert deve_perguntar_formato_nfse(outro) is False


def test_opcoes_e_valores_aceitos_pelo_pipeline():
    assert OPCOES_FORMATO_NFSE == (("abrasf", "ABRASF"), ("conjunto", "CONJUNTO DE DADOS"))
    assert tuple(v for v, _ in OPCOES_FORMATO_NFSE) == NFSE_FORMATOS


def test_altura_explicita_do_dialogo():
    # `height=None` deixa o AlertDialog invisível no Flet desktop (Windows).
    assert isinstance(ALTURA_DIALOGO_FORMATO_NFSE, int) and ALTURA_DIALOGO_FORMATO_NFSE > 0
