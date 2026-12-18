"""Tabela de despacho do `parse()` (`_ROTAS_PARSE` + gerador `_rotas_aplicaveis`).

Refatoração pura do roteamento "layout (+ gate) -> parser próprio": estes
testes fixam (a) o handler certo por layout, (b) a queda no fluxo comum
quando o gate não casa ou o layout não tem rota, (c) a preguiça do gerador
(gates depois do primeiro que casa não são avaliados) e (d) a integridade da
tabela (chaves são LAYOUT_ existentes, handlers são métodos existentes).
"""
import pytest

from src.extractors import pdf_extractor as pe
from src.extractors.pdf_extractor import SPPdfExtractor

TEXTO = "Texto de teste com mais de cinquenta caracteres para o parse() seguir adiante.\n" * 2

ROTAS_ESPERADAS = {
    pe.LAYOUT_DANFE_PRODUTO: '_parse_danfe_produto',
    pe.LAYOUT_CAMPINAS: '_parse_campinas_novanfse',
    pe.LAYOUT_NATAL: '_parse_natal',
    pe.LAYOUT_FORTALEZA: '_parse_fortaleza_escaneada',
    pe.LAYOUT_DACTE_OS: '_parse_dacte_os',
    pe.LAYOUT_ELDORADO_DO_SUL: '_parse_eldorado_do_sul',
    pe.LAYOUT_RAIZEN: '_parse_raizen',
    pe.LAYOUT_JUAZEIRO: '_parse_juazeiro',
}
COM_GATE = {pe.LAYOUT_CAMPINAS, pe.LAYOUT_FORTALEZA}


class _FluxoComum(Exception):
    """Levantada pelo 1º `_extrair_*` do fluxo comum: prova que o parse() não despachou."""


def _extrator(monkeypatch, layout, texto=TEXTO):
    ex = SPPdfExtractor('inexistente.pdf')
    ex.raw_text = texto
    monkeypatch.setattr(ex, '_detect_layout', lambda: layout)

    def _comum():
        raise _FluxoComum()
    monkeypatch.setattr(ex, '_extrair_numero', _comum)
    return ex


def _handlers_mockados(monkeypatch, ex):
    chamados = []
    for nome in set(ROTAS_ESPERADAS.values()):
        monkeypatch.setattr(ex, nome, lambda nome=nome: chamados.append(nome) or ('NOTA', nome))
    return chamados


def _gates(monkeypatch, campinas, fortaleza):
    monkeypatch.setattr(pe._campinas_nova, 'eh_campinas_novanfse', lambda t: campinas)
    monkeypatch.setattr(pe._fort_esc, 'eh_leitura_sem_grade', lambda t: fortaleza)


# (a) cada layout com rota especial despacha para o handler certo
@pytest.mark.parametrize('layout,handler', sorted(ROTAS_ESPERADAS.items()))
def test_layout_despacha_para_handler(monkeypatch, layout, handler):
    _gates(monkeypatch, campinas=True, fortaleza=True)
    ex = _extrator(monkeypatch, layout)
    chamados = _handlers_mockados(monkeypatch, ex)
    assert ex.parse() == ('NOTA', handler)
    assert chamados == [handler]
    assert ex.layout == layout


def test_campinas_gate_real_casa_com_marcadores_do_portal_novo(monkeypatch):
    texto = ("PREFEITURA MUNICIPAL DE CAMPINAS\nNOTA FISCAL DE SERVIÇOS ELETRÔNICA\n"
             "Consulte em novanfse.campinas.sp.gov.br\n" + TEXTO)
    ex = _extrator(monkeypatch, pe.LAYOUT_CAMPINAS, texto)
    chamados = _handlers_mockados(monkeypatch, ex)
    assert ex.parse() == ('NOTA', '_parse_campinas_novanfse')
    assert chamados == ['_parse_campinas_novanfse']


# (b) gate que não casa -> fluxo comum
@pytest.mark.parametrize('layout', sorted(COM_GATE))
def test_gate_falso_cai_no_fluxo_comum(monkeypatch, layout):
    _gates(monkeypatch, campinas=False, fortaleza=False)
    ex = _extrator(monkeypatch, layout)
    chamados = _handlers_mockados(monkeypatch, ex)
    with pytest.raises(_FluxoComum):
        ex.parse()
    assert chamados == []


def test_gates_reais_sem_marcador_caem_no_fluxo_comum(monkeypatch):
    for layout in sorted(COM_GATE):
        ex = _extrator(monkeypatch, layout)
        chamados = _handlers_mockados(monkeypatch, ex)
        with pytest.raises(_FluxoComum):
            ex.parse()
        assert chamados == []


@pytest.mark.parametrize('layout', [pe.LAYOUT_NACIONAL, pe.LAYOUT_SALVADOR, pe.LAYOUT_SAO_PAULO])
def test_layout_sem_rota_cai_no_fluxo_comum(monkeypatch, layout):
    _gates(monkeypatch, campinas=True, fortaleza=True)
    ex = _extrator(monkeypatch, layout)
    chamados = _handlers_mockados(monkeypatch, ex)
    with pytest.raises(_FluxoComum):
        ex.parse()
    assert chamados == []


def test_gate_de_outro_layout_nao_e_avaliado(monkeypatch):
    avaliados = []
    monkeypatch.setattr(pe._campinas_nova, 'eh_campinas_novanfse',
                        lambda t: avaliados.append('campinas') or True)
    monkeypatch.setattr(pe._fort_esc, 'eh_leitura_sem_grade',
                        lambda t: avaliados.append('fortaleza') or True)
    ex = _extrator(monkeypatch, pe.LAYOUT_NATAL)
    _handlers_mockados(monkeypatch, ex)
    assert ex.parse() == ('NOTA', '_parse_natal')
    assert avaliados == []


def test_texto_curto_retorna_none_sem_despachar(monkeypatch):
    ex = _extrator(monkeypatch, pe.LAYOUT_NATAL, texto='curto')
    chamados = _handlers_mockados(monkeypatch, ex)
    assert ex.parse() is None
    assert chamados == []


# (c) gerador preguiçoso e ordenado
def test_gerador_preguicoso_para_no_primeiro_gate_que_casa(monkeypatch):
    contagem = {'g1': 0, 'g2': 0, 'g3': 0}

    def gate(nome, resultado):
        def _g(ext):
            contagem[nome] += 1
            return resultado
        return _g

    tabela = {'layout_teste': ((gate('g1', False), '_h1'),
                               (gate('g2', True), '_h2'),
                               (gate('g3', True), '_h3'))}
    monkeypatch.setattr(SPPdfExtractor, '_ROTAS_PARSE', tabela)
    ex = SPPdfExtractor('inexistente.pdf')
    ex.layout = 'layout_teste'
    for nome in ('_h1', '_h2', '_h3'):
        monkeypatch.setattr(ex, nome, lambda nome=nome: nome, raising=False)

    gerador = ex._rotas_aplicaveis()
    assert contagem == {'g1': 0, 'g2': 0, 'g3': 0}  # nada avaliado antes do next()
    assert next(gerador)() == '_h2'
    assert contagem == {'g1': 1, 'g2': 1, 'g3': 0}  # g3 nunca avaliado
    # Consumido inteiro, preserva a ordem da tabela.
    assert [h() for h in ex._rotas_aplicaveis()] == ['_h2', '_h3']


def test_gerador_vazio_para_layout_sem_rota():
    ex = SPPdfExtractor('inexistente.pdf')
    ex.layout = pe.LAYOUT_GENERICO
    assert next(ex._rotas_aplicaveis(), None) is None


# (d) integridade da tabela
def test_tabela_tem_exatamente_as_rotas_esperadas():
    assert {k: [h for _, h in rotas] for k, rotas in SPPdfExtractor._ROTAS_PARSE.items()} == \
        {k: [h] for k, h in ROTAS_ESPERADAS.items()}
    assert {k for k, rotas in SPPdfExtractor._ROTAS_PARSE.items()
            if any(g is not None for g, _ in rotas)} == COM_GATE


def test_chaves_sao_layouts_existentes_e_handlers_sao_metodos():
    layouts = {v for k, v in vars(pe).items() if k.startswith('LAYOUT_') and isinstance(v, str)}
    for layout, rotas in SPPdfExtractor._ROTAS_PARSE.items():
        assert layout in layouts, layout
        assert rotas, layout
        for gate, nome in rotas:
            assert gate is None or callable(gate)
            assert callable(getattr(SPPdfExtractor, nome, None)), nome
