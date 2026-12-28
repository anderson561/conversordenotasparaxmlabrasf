import flet as ft
import os
import threading
from datetime import datetime, date
from src.main import run_batch_conversion, run_contrato_conversion, separar_por_formato
from src.gui_selecao import (
    LARGURA_DIALOGO, AnaliseArquivo, altura_dialogo, analise_de_notas, deve_mostrar_dialogo,
    caminho_xml_arquivo_unico, montar_grupos, montar_paginas_por_arquivo, nao_selecionaveis,
    ALTURA_DIALOGO_FORMATO_NFSE, LARGURA_DIALOGO_FORMATO_NFSE, OPCOES_FORMATO_NFSE,
    deve_perguntar_formato_nfse,
)
from src.models.contrato_locacao_model import ContratoLocacao, EntidadeContrato
from src.version import APP_VERSION
from src.utils import auto_updater
from src.utils import tesseract_config
from src.utils.erros import descrever_erro
from src.utils.pdf_senha import ColetorDeSenhas, pdf_desprotegido, pdf_protegido

def main(page: ft.Page):
    page.title = "Conversor NFS-e para ABRASF XML"
    page.theme_mode = ft.ThemeMode.DARK
    page.window_width = 780
    page.window_height = 750
    page.window_resizable = True
    page.padding = 30
    page.vertical_alignment = ft.MainAxisAlignment.START

    # ---------------------------------------------------------------
    # Atualização automática (GitHub Releases)
    # ---------------------------------------------------------------
    update_status_text = ft.Text("", color="white54", size=11)

    def aplicar_atualizacao(release):
        dialog.open = False
        page.update()

        progress_dialog_text = ft.Text("Baixando atualização... 0%")
        progress_dialog_bar = ft.ProgressBar(width=320, value=0)
        progress_dialog = ft.AlertDialog(
            title=ft.Text("Atualizando"),
            content=ft.Column([progress_dialog_text, progress_dialog_bar], tight=True),
            modal=True,
        )
        page.overlay.append(progress_dialog)
        progress_dialog.open = True
        page.update()

        def on_progress(frac):
            progress_dialog_bar.value = frac
            progress_dialog_text.value = f"Baixando atualização... {int(frac * 100)}%"
            page.update()

        def run():
            try:
                # O asset depende do formato desta instalação: pasta (onedir)
                # baixa o instalador (ou, na falta dele, o .zip); executável
                # único (onefile) baixa o .exe.
                asset, tipo = auto_updater.find_update_asset(release)
                if not asset:
                    progress_dialog.open = False
                    esperado = ("instalador nem o .zip" if auto_updater.is_onedir()
                                else ".exe")
                    page.snack_bar = ft.SnackBar(ft.Text(
                        f"Release encontrado, mas sem o {esperado} anexado como asset."))
                    page.snack_bar.open = True
                    page.update()
                    return

                dest, tipo = auto_updater.download_update_to_temp(
                    release, progress_callback=on_progress)

                if not auto_updater.is_frozen():
                    progress_dialog.open = False
                    page.snack_bar = ft.SnackBar(ft.Text(
                        "Download concluído, mas rodando via código-fonte "
                        "(não .exe) — nada para substituir aqui."))
                    page.snack_bar.open = True
                    page.update()
                    return

                progress_dialog_text.value = (
                    "Instalando a nova versão. O conversor vai fechar e abrir "
                    "sozinho em alguns segundos." if tipo != "setup" else
                    "Instalando a nova versão. O conversor vai fechar, o "
                    "instalador mostra o andamento e o conversor abre sozinho no fim.")
                page.update()
                auto_updater.apply_update_and_restart(dest, tipo)
            except Exception as ex:
                progress_dialog.open = False
                page.snack_bar = ft.SnackBar(ft.Text(f"Falha ao atualizar: {descrever_erro(ex)}"))
                page.snack_bar.open = True
                page.update()

        threading.Thread(target=run, daemon=True).start()

    def mostrar_dialog_atualizacao(release):
        nonlocal dialog
        def on_atualizar(e):
            aplicar_atualizacao(release)

        def on_depois(e):
            dialog.open = False
            page.update()

        dialog = ft.AlertDialog(
            title=ft.Text(f"Nova versão disponível: {release['version']}"),
            content=ft.Text(
                f"Você está usando a v{APP_VERSION}. Deseja baixar e instalar "
                f"a {release['version']} agora? O app será reiniciado."
            ),
            actions=[
                ft.TextButton("Depois", on_click=on_depois),
                ft.ElevatedButton("Atualizar agora", on_click=on_atualizar),
            ],
        )
        page.overlay.append(dialog)
        dialog.open = True
        page.update()

    dialog = None

    def verificar_atualizacoes(e=None, silencioso=False):
        if not silencioso:
            update_status_text.value = "Verificando atualizações..."
            page.update()

        def run():
            release = auto_updater.check_latest_release()
            if release:
                update_status_text.value = f"Nova versão disponível: {release['version']}"
                page.update()
                mostrar_dialog_atualizacao(release)
            elif not silencioso:
                update_status_text.value = "Você já está na versão mais recente."
                page.update()

        threading.Thread(target=run, daemon=True).start()

    btn_verificar_atualizacoes = ft.TextButton(
        "Verificar atualizações",
        icon=ft.icons.SYSTEM_UPDATE,
        on_click=lambda e: verificar_atualizacoes(e, silencioso=False),
    )

    def avisar_se_update_falhou():
        """Uma atualização que não conseguiu se instalar relançava a versão
        ANTIGA sem dizer nada — o usuário ficava achando que tinha atualizado
        (achado real 2026-09-11: o app estava aberto em outra janela, o
        `move` do executável falhou e a v1.7.0 nunca entrou). Agora o script
        de troca deixa o motivo registrado e ele é mostrado aqui."""
        motivo = auto_updater.ler_falha_pendente()
        if not motivo:
            return
        page.snack_bar = ft.SnackBar(
            ft.Text("A última atualização não foi instalada. " + motivo.replace("\n", " ")),
            duration=15000,
        )
        page.snack_bar.open = True
        page.update()

    def faxina_de_updates():
        """Restos de atualizações antigas em %TEMP% (um .exe baixado e não
        instalado ocupa mais de 100 MB). Em segundo plano, sem incomodar."""
        try:
            auto_updater.limpar_restos_de_updates(
                pasta_da_instalacao=(auto_updater.pasta_do_app()
                                     if auto_updater.is_frozen() else None))
        except Exception:
            pass

    avisar_se_update_falhou()
    threading.Thread(target=faxina_de_updates, daemon=True).start()

    # Checagem automática ao abrir, sem bloquear a UI nem incomodar se
    # o GitHub estiver fora do ar / sem Release publicado ainda.
    verificar_atualizacoes(silencioso=True)

    # ---------------------------------------------------------------
    # Aviso de Tesseract OCR ausente (ou sem os idiomas por/eng)
    # ---------------------------------------------------------------
    # O Tesseract não vai no instalador: sem ele, PDF escaneado não converte.
    # Faixa laranja (mesma cor dos avisos "Atenção") que NÃO bloqueia o uso -
    # PDF digital segue convertendo normalmente. A verificação roda em
    # segundo plano (executa `tesseract --list-langs`), sem atrasar a janela.
    aviso_tesseract_texto = ft.Text("", color="white", size=12, expand=True)

    def fechar_aviso_tesseract(e):
        aviso_tesseract.visible = False
        page.update()

    aviso_tesseract = ft.Container(
        content=ft.Row([
            ft.Icon(ft.icons.WARNING_AMBER, color="white"),
            aviso_tesseract_texto,
            ft.IconButton(ft.icons.CLOSE, icon_color="white", tooltip="Fechar aviso",
                          on_click=fechar_aviso_tesseract),
        ], vertical_alignment=ft.CrossAxisAlignment.START),
        bgcolor=ft.colors.ORANGE_800,
        border_radius=8,
        padding=10,
        visible=False,
    )

    def verificar_tesseract_ao_abrir():
        try:
            aviso = tesseract_config.texto_aviso_tesseract(tesseract_config.verificar_tesseract())
        except Exception as ex:  # diagnóstico nunca derruba a GUI
            print(f"[AVISO] Não foi possível verificar o Tesseract OCR: {descrever_erro(ex)}")
            return
        if not aviso:
            return
        aviso_tesseract_texto.value = aviso
        aviso_tesseract.visible = True
        page.update()

    threading.Thread(target=verificar_tesseract_ao_abrir, daemon=True).start()

    # ---------------------------------------------------------------
    # Componentes de UI — Seleção de arquivos PDF
    # ---------------------------------------------------------------
    input_dir_text  = ft.TextField(label="Pasta de Entrada (PDFs)", expand=True, read_only=True)
    output_dir_text = ft.TextField(label="Pasta de Saída (XMLs)",   expand=True, read_only=True)

    progress_bar = ft.ProgressBar(width=720, color="blue", value=0, visible=False)
    status_text  = ft.Text("Aguardando início...", color="white70")
    log_area     = ft.ListView(expand=True, spacing=5, padding=10, auto_scroll=True)

    selected_files = []

    # ---------------------------------------------------------------
    # Dropdown de formato
    # ---------------------------------------------------------------
    format_dropdown = ft.Dropdown(
        label="Tipo de Arquivo",
        value="abrasf",
        options=[
            ft.dropdown.Option("abrasf",          "NFS-e (Padrão ABRASF 2.01)"),
            ft.dropdown.Option("nfe",              "NF-e (DANFE Estadual - Modelo 55)"),
            # Só os DACTE OS do PDF; NFS-e/NF-e são ignoradas (ver `separar_por_formato`).
            ft.dropdown.Option("cteos",            "CT-e OS (DACTE OS - Modelo 67)"),
            ft.dropdown.Option("contrato_locacao", "Contrato de Locação (ABRASF XML)"),
        ],
        width=350
    )

    # ---------------------------------------------------------------
    # Campos do formulário — Contrato de Locação
    # ---------------------------------------------------------------
    # Locador (→ Tomador no XML)
    locador_nome    = ft.TextField(label="Locador — Razão Social / Nome",      expand=True)
    locador_doc     = ft.TextField(label="Locador — CNPJ / CPF",               width=200)
    locador_im      = ft.TextField(label="Locador — Inscrição Municipal",       width=200)
    locador_end     = ft.TextField(label="Locador — Logradouro",                expand=True)
    locador_num     = ft.TextField(label="Nº",   width=80)
    locador_bairro  = ft.TextField(label="Bairro",                             expand=True)
    locador_mun     = ft.TextField(label="Cód. Município (IBGE)", value="2927408", width=160)
    locador_uf      = ft.TextField(label="UF",   value="BA",  width=60)
    locador_cep     = ft.TextField(label="CEP",  width=110)

    # Locatário (→ Prestador no XML)
    locatario_nome   = ft.TextField(label="Locatário — Razão Social / Nome",   expand=True)
    locatario_doc    = ft.TextField(label="Locatário — CNPJ / CPF",            width=200)
    locatario_im     = ft.TextField(label="Locatário — Inscrição Municipal",    width=200)
    locatario_end    = ft.TextField(label="Locatário — Logradouro",             expand=True)
    locatario_num    = ft.TextField(label="Nº",  width=80)
    locatario_bairro = ft.TextField(label="Bairro",                            expand=True)
    locatario_mun    = ft.TextField(label="Cód. Município (IBGE)", value="2927408", width=160)
    locatario_uf     = ft.TextField(label="UF",  value="BA",  width=60)
    locatario_cep    = ft.TextField(label="CEP", width=110)

    # Dados do serviço
    valor_mensal_field   = ft.TextField(label="Valor Mensal (R$)", width=180, value="1100.00")
    discriminacao_field  = ft.TextField(
        label="Discriminação do Serviço",
        expand=True,
        value="Locação de veículo conforme contrato",
        multiline=True,
        min_lines=2,
        max_lines=4
    )
    aliquota_field       = ft.TextField(label="Alíquota ISS (ex: 0.03)", width=160, value="0.03")
    servico_codigo_field = ft.TextField(label="Código Serviço LC116",    width=160, value="0601")

    # ---------------------------------------------------------------
    # DatePicker — Data de Emissão
    # ---------------------------------------------------------------
    data_emissao_label = ft.Text("Data de Emissão: (não selecionada)", color="white70")
    selected_date: list[date] = [datetime.now().date()]   # mutável via lista
    data_emissao_label.value = f"Data de Emissão: {selected_date[0].strftime('%d/%m/%Y')}"

    def on_date_picked(e):
        if e.control.value:
            selected_date[0] = e.control.value.date() if isinstance(e.control.value, datetime) else e.control.value
            data_emissao_label.value = f"Data de Emissão: {selected_date[0].strftime('%d/%m/%Y')}"
            page.update()

    date_picker = ft.DatePicker(
        on_change=on_date_picked,
        first_date=datetime(2020, 1, 1),
        last_date=datetime(2030, 12, 31),
        value=datetime.now(),
    )
    page.overlay.append(date_picker)

    btn_data = ft.ElevatedButton(
        "Escolher Data",
        icon=ft.icons.CALENDAR_MONTH,
        on_click=lambda _: date_picker.pick_date(),
    )

    # ---------------------------------------------------------------
    # Painel do formulário de contrato (visível apenas quando selecionado)
    # ---------------------------------------------------------------
    contrato_panel = ft.Column([
        ft.Divider(),
        ft.Text("📋 Dados do Contrato de Locação", size=16, weight=ft.FontWeight.BOLD, color="lightblue"),

        # Locador
        ft.Text("Locador (→ Tomador no XML)", color="orange", weight=ft.FontWeight.W_600),
        ft.Row([locador_nome, locador_doc, locador_im]),
        ft.Row([locador_end, locador_num]),
        ft.Row([locador_bairro, locador_mun, locador_uf, locador_cep]),

        ft.Divider(height=4),

        # Locatário
        ft.Text("Locatário (→ Prestador no XML)", color="lightgreen", weight=ft.FontWeight.W_600),
        ft.Row([locatario_nome, locatario_doc, locatario_im]),
        ft.Row([locatario_end, locatario_num]),
        ft.Row([locatario_bairro, locatario_mun, locatario_uf, locatario_cep]),

        ft.Divider(height=4),

        # Serviço / Valores
        ft.Text("Dados do Serviço / Valores", color="white70", weight=ft.FontWeight.W_600),
        ft.Row([valor_mensal_field, aliquota_field, servico_codigo_field]),
        ft.Row([discriminacao_field]),

        # Data de Emissão
        ft.Divider(height=4),
        ft.Row([btn_data, data_emissao_label], spacing=16),
    ], visible=False, spacing=8)

    # Painel PDF (visível por padrão)
    pdf_panel = ft.Column([
        ft.Row([
            input_dir_text,
            ft.Tooltip(
                message="Selecionar Pasta",
                content=ft.IconButton(ft.icons.FOLDER_OPEN, on_click=lambda _: input_picker.get_directory_path())
            ),
            ft.Tooltip(
                message="Selecionar Arquivos Individualmente",
                content=ft.IconButton(ft.icons.PICTURE_AS_PDF,
                    on_click=lambda _: file_picker.pick_files(allow_multiple=True, allowed_extensions=["pdf"]))
            )
        ]),
        ft.Row([
            output_dir_text,
            ft.Tooltip(
                message="Selecionar Pasta de Destino",
                content=ft.IconButton(ft.icons.DRIVE_FILE_MOVE, on_click=lambda _: output_picker.get_directory_path())
            )
        ]),
    ], visible=True, spacing=8)

    # Seleção de pasta de saída também usada pelo contrato
    output_contrato_dir = ft.TextField(label="Pasta de Saída (XML do Contrato)", expand=True, read_only=True)
    output_contrato_panel = ft.Row([
        output_contrato_dir,
        ft.Tooltip(
            message="Selecionar Pasta de Destino",
            content=ft.IconButton(
                ft.icons.DRIVE_FILE_MOVE,
                on_click=lambda _: output_contrato_picker.get_directory_path()
            )
        )
    ], visible=False)

    def on_output_contrato_result(e):
        if e.path:
            output_contrato_dir.value = e.path
            page.update()

    output_contrato_picker = ft.FilePicker(on_result=on_output_contrato_result)
    page.overlay.append(output_contrato_picker)

    # ---------------------------------------------------------------
    # Dialogs de seleção de arquivos PDF
    # ---------------------------------------------------------------
    def on_input_result(e):
        nonlocal selected_files
        if e.path:
            input_dir_text.value = e.path
            selected_files = []
            page.update()

    def on_file_result(e):
        nonlocal selected_files
        if e.files:
            selected_files = [f.path for f in e.files]
            input_dir_text.value = f"{len(selected_files)} arquivo(s) selecionado(s)"
            page.update()

    def on_output_result(e):
        if e.path:
            output_dir_text.value = e.path
            page.update()

    input_picker  = ft.FilePicker(on_result=on_input_result)
    file_picker   = ft.FilePicker(on_result=on_file_result)
    output_picker = ft.FilePicker(on_result=on_output_result)
    page.overlay.extend([input_picker, file_picker, output_picker])

    # ---------------------------------------------------------------
    # Alternância de painéis conforme formato
    # ---------------------------------------------------------------
    def on_format_change(e):
        is_contrato = format_dropdown.value == "contrato_locacao"
        pdf_panel.visible            = not is_contrato
        contrato_panel.visible       = is_contrato
        output_contrato_panel.visible = is_contrato
        page.update()

    format_dropdown.on_change = on_format_change

    # ---------------------------------------------------------------
    # Log helpers
    # ---------------------------------------------------------------
    def add_log(msg, color="white"):
        log_area.controls.append(ft.Text(msg, color=color, size=12))
        page.update()

    def update_progress(progress, message):
        progress_bar.value = progress
        status_text.value  = message
        # [ERRO] em vermelho (ex.: NF-e sem itens, que o Domínio rejeita) e
        # [AVISO] em laranja - mesmas cores dos logs emitidos pela própria GUI.
        msg = message or ""
        add_log(message, "red" if msg.startswith("[ERRO]") else "orange" if msg.startswith("[AVISO]") else "white")
        page.update()

    # ---------------------------------------------------------------
    # Senhas de PDFs protegidos
    # ---------------------------------------------------------------
    def pedir_senhas(protegidos, total_arquivos, ao_terminar):
        """Pede a senha de cada PDF protegido, um diálogo modal por vez,
        encadeado por callbacks (roda na thread da UI; nunca bloqueia nem é
        chamado da thread de conversão). Ao resolver o último, chama
        `ao_terminar(coletor)` — o `coletor` traz senhas/pulados/cancelado.
        As senhas ficam só em memória: nada é gravado em disco nem em log."""
        coletor = ColetorDeSenhas(protegidos, total_arquivos)

        def mostrar():
            arquivo = coletor.atual
            if arquivo is None:
                ao_terminar(coletor)
                return

            resolvido = [False]
            campo = ft.TextField(
                label="Senha", password=True, can_reveal_password=True,
                autofocus=True, width=340,
            )

            def fechar():
                resolvido[0] = True
                campo.value = ""  # não deixa a senha digitada na árvore de controles
                dlg.open = False
                page.update()

            def confirmar(e):
                senha = campo.value or ""
                if not senha:
                    campo.error_text = "Informe a senha."
                elif coletor.tentar(senha):
                    fechar()
                    mostrar()
                    return
                else:
                    campo.error_text = "Senha incorreta. Tente novamente."
                campo.value = ""
                campo.focus()
                page.update()

            def pular(e):
                fechar()
                coletor.pular()
                mostrar()

            def cancelar(e=None):
                if resolvido[0]:
                    return
                fechar()
                coletor.cancelar()
                ao_terminar(coletor)

            campo.on_submit = confirmar  # Enter confirma

            acoes = [ft.TextButton("Cancelar", on_click=cancelar)]
            if coletor.pode_pular:
                acoes.append(ft.TextButton("Pular este arquivo", on_click=pular))
            acoes.append(ft.ElevatedButton("OK", on_click=confirmar))

            dlg = ft.AlertDialog(
                modal=True,
                title=ft.Text("PDF protegido por senha"),
                content=ft.Column(
                    [
                        ft.Text(os.path.basename(arquivo), weight=ft.FontWeight.BOLD),
                        ft.Text("Informe a senha para abrir este arquivo."),
                        campo,
                    ],
                    tight=True,
                ),
                actions=acoes,
                actions_alignment=ft.MainAxisAlignment.END,
                on_dismiss=cancelar,
            )
            page.overlay.append(dlg)
            dlg.open = True
            page.update()

        mostrar()

    # ---------------------------------------------------------------
    # Processamento principal
    # ---------------------------------------------------------------
    def start_processing(e):
        """Clique em "Iniciar Conversão": com a opção NFS-e do dropdown, pergunta
        antes o formato do XML (ABRASF x CONJUNTO DE DADOS do Domínio); nas
        demais opções segue direto (a escolha não se aplica a elas)."""
        if not deve_perguntar_formato_nfse(format_dropdown.value):
            iniciar_conversao("abrasf")
            return
        try:
            escolher_formato_nfse(iniciar_conversao)
        except Exception as ex:
            add_log(f"[ERRO] Não foi possível abrir a escolha de formato: {descrever_erro(ex)}", "red")

    def escolher_formato_nfse(ao_escolher):
        """Diálogo modal ABRASF / CONJUNTO DE DADOS / Cancelar; só depois da
        escolha a conversão começa, com o formato escolhido."""
        def fechar():
            dlg.open = False
            page.update()

        def escolher(formato):
            def handler(ev):
                fechar()
                try:
                    ao_escolher(formato)
                except Exception as ex:
                    add_log(f"[ERRO] {descrever_erro(ex)}", "red")
            return handler

        def cancelar(ev):
            fechar()
            status_text.value = "Conversão cancelada."
            add_log("[*] Conversão cancelada: nenhum formato escolhido.", "orange")

        botoes = [ft.ElevatedButton(rotulo, on_click=escolher(valor)) for valor, rotulo in OPCOES_FORMATO_NFSE]
        # Altura SEMPRE explícita: `height=None` colapsa o AlertDialog no Flet
        # desktop (ver o comentário de 2026-09-16 na seleção de páginas).
        dlg = ft.AlertDialog(
            modal=True,
            title=ft.Text("Formato do XML das NFS-e"),
            content=ft.Container(
                content=ft.Column(
                    [
                        ft.Text("Escolha o formato de saída das notas fiscais de serviço:"),
                        ft.Row(botoes, wrap=True),
                    ],
                    tight=True,
                ),
                height=ALTURA_DIALOGO_FORMATO_NFSE,
                width=LARGURA_DIALOGO_FORMATO_NFSE,
            ),
            actions=[ft.TextButton("Cancelar", on_click=cancelar)],
            actions_alignment=ft.MainAxisAlignment.END,
        )
        page.overlay.append(dlg)
        dlg.open = True
        page.update()

    def iniciar_conversao(nfse_formato):
        is_contrato = format_dropdown.value == "contrato_locacao"

        # Validação de saída
        out_dir = output_contrato_dir.value if is_contrato else output_dir_text.value
        if not out_dir:
            page.snack_bar = ft.SnackBar(ft.Text("Por favor, selecione a pasta de saída!"))
            page.snack_bar.open = True
            page.update()
            return

        if not is_contrato and not input_dir_text.value:
            page.snack_bar = ft.SnackBar(ft.Text("Por favor, selecione os arquivos/pasta de entrada!"))
            page.snack_bar.open = True
            page.update()
            return

        if is_contrato:
            # Validação mínima dos campos do contrato
            erros = []
            if not locador_nome.value.strip():
                erros.append("Nome do Locador é obrigatório")
            if not locador_doc.value.strip():
                erros.append("CNPJ/CPF do Locador é obrigatório")
            if not locatario_nome.value.strip():
                erros.append("Nome do Locatário é obrigatório")
            if not locatario_doc.value.strip():
                erros.append("CNPJ/CPF do Locatário é obrigatório")
            if not valor_mensal_field.value.strip():
                erros.append("Valor Mensal é obrigatório")
            if erros:
                page.snack_bar = ft.SnackBar(ft.Text(" | ".join(erros)))
                page.snack_bar.open = True
                page.update()
                return

        files_to_check = []
        if not is_contrato:
            if selected_files:
                files_to_check = list(selected_files)  # cópia: "Pular" não pode alterar a seleção da tela
            elif input_dir_text.value and os.path.isdir(input_dir_text.value):
                files_to_check = [os.path.join(input_dir_text.value, f) for f in os.listdir(input_dir_text.value) if f.lower().endswith('.pdf')]

        # Fixado ANTES dos diálogos de senha: pular arquivos de um lote não pode
        # transformá-lo em "arquivo único" (mudaria o fluxo e o nome dos XMLs).
        arquivo_unico = len(files_to_check) == 1
        senhas = {}      # caminho -> senha (só em memória, só nesta execução)
        pulados = []     # PDFs protegidos que o usuário optou por não converter
        avisos_iniciais = []

        def do_run(selected_pages=None, lote=None):
            """`lote`: `(pdf_files, paginas_por_arquivo)` escolhido na janela de
            seleção com vários PDFs (ver `src/gui_selecao.py`); `None` = lote
            completo, como antes."""
            process_btn.disabled = True
            progress_bar.visible = True
            log_area.controls.clear()
            add_log("[*] Iniciando processamento...", "blue")
            if format_dropdown.value == "abrasf":
                add_log("[*] Formato do XML das NFS-e: "
                        + ("CONJUNTO DE DADOS (Domínio)" if nfse_formato == "conjunto" else "ABRASF 2.01"), "blue")
            for aviso in avisos_iniciais:
                add_log(aviso, "orange")
            page.update()

            def run():
                try:
                    if is_contrato:
                        # Montar objeto ContratoLocacao
                        dt_emissao = datetime.combine(selected_date[0], datetime.min.time())
                        contrato = ContratoLocacao(
                            locador=EntidadeContrato(
                                cnpj_cpf=locador_doc.value.strip(),
                                razao_social=locador_nome.value.strip(),
                                inscricao_municipal=locador_im.value.strip() or None,
                                logradouro=locador_end.value.strip() or "Não informado",
                                numero=locador_num.value.strip() or "S/N",
                                bairro=locador_bairro.value.strip() or "Não informado",
                                codigo_municipio=locador_mun.value.strip() or "2927408",
                                uf=locador_uf.value.strip() or "BA",
                                cep=locador_cep.value.strip() or "00000000",
                            ),
                            locatario=EntidadeContrato(
                                cnpj_cpf=locatario_doc.value.strip(),
                                razao_social=locatario_nome.value.strip(),
                                inscricao_municipal=locatario_im.value.strip() or None,
                                logradouro=locatario_end.value.strip() or "Não informado",
                                numero=locatario_num.value.strip() or "S/N",
                                bairro=locatario_bairro.value.strip() or "Não informado",
                                codigo_municipio=locatario_mun.value.strip() or "2927408",
                                uf=locatario_uf.value.strip() or "BA",
                                cep=locatario_cep.value.strip() or "00000000",
                            ),
                            valor_mensal=float(valor_mensal_field.value.replace(",", ".")),
                            discriminacao=discriminacao_field.value.strip(),
                            aliquota_iss=float(aliquota_field.value.replace(",", ".")),
                            servico_codigo=servico_codigo_field.value.strip() or "0601",
                            data_emissao=dt_emissao,
                        )
                        run_contrato_conversion(
                            contrato=contrato,
                            output_dir=out_dir,
                            progress_callback=update_progress
                        )
                    else:
                        if arquivo_unico:
                            from src.main import run_conversion
                            # Chama run_conversion direto se for um único arquivo, pois suporta selected_pages
                            # Prefixo dos XMLs = nome do PDF ORIGINAL (antes: "temp.xml"
                            # fixo -> "temp_Pagina_1_NF_<n>.xml"; achado real 2026-10-27).
                            output_xml = caminho_xml_arquivo_unico(files_to_check[0], out_dir)
                            run_conversion(
                                pdf_path=files_to_check[0],
                                output_xml_path=output_xml,
                                output_format=format_dropdown.value,
                                selected_pages=selected_pages,
                                progress_callback=update_progress,
                                password=senhas.get(files_to_check[0]),
                                nfse_format=nfse_formato,
                            )
                            update_progress(1.0, f"[+] Concluído! XMLs gerados em {out_dir}")
                        else:
                            if lote is not None:
                                entrada = dict(pdf_files=list(lote[0]), paginas_por_arquivo=lote[1])
                            elif pulados:
                                entrada = dict(pdf_files=list(files_to_check))
                            else:
                                entrada = dict(
                                    input_dir=input_dir_text.value if not selected_files else None,
                                    pdf_files=selected_files if selected_files else None,
                                )
                            run_batch_conversion(
                                output_dir=out_dir,
                                progress_callback=update_progress,
                                output_format=format_dropdown.value,
                                senhas=senhas,
                                nfse_format=nfse_formato,
                                **entrada
                            )

                    page.snack_bar = ft.SnackBar(ft.Text("Processamento concluído com sucesso!"))
                    page.snack_bar.open = True
                except Exception as ex:
                    # `str(ex)` pode ser vazio (ex.: PDFPasswordIncorrect do pdfminer):
                    # nunca mostrar "Erro:" em branco.
                    add_log(f"[ERRO] {descrever_erro(ex)}", "red")
                    page.snack_bar = ft.SnackBar(ft.Text(f"Erro: {descrever_erro(ex)}"))
                    page.snack_bar.open = True
                finally:
                    process_btn.disabled = False
                    page.update()

            threading.Thread(target=run, daemon=True).start()

        def analisar_varios():
            """Vários PDFs: pré-analisa cada um numa thread (OCR pode ser lento),
            com progresso no log, e — se algum tiver mais de uma nota válida —
            mostra UMA janela com as notas agrupadas por arquivo. A lógica pura
            (agrupamento, mapa arquivo->páginas, decisão de mostrar) fica em
            `src/gui_selecao.py`, coberta por testes; este código Flet não é."""
            from src.extractors.pdf_extractor import SPPdfExtractor

            process_btn.disabled = True
            progress_bar.visible = True
            progress_bar.value = 0
            log_area.controls.clear()
            add_log(f"[*] Pré-analisando {len(files_to_check)} PDFs para seleção de notas...", "blue")
            page.update()

            def analisar():
                analises = []
                total = len(files_to_check)
                try:
                    for i, caminho in enumerate(files_to_check):
                        nome = os.path.basename(caminho)
                        progress_bar.value = i / total
                        status_text.value = f"Pré-analisando ({i + 1}/{total}): {nome}"
                        add_log(status_text.value)
                        try:
                            with pdf_desprotegido(caminho, senhas.get(caminho)) as pdf_legivel:
                                nfse_list = SPPdfExtractor(pdf_legivel).parse_multiple()
                            nfse_list, _ = separar_por_formato(nfse_list, format_dropdown.value)
                            analise = analise_de_notas(caminho, nfse_list)
                            add_log(f"    {nome}: {len(analise.notas)} nota(s) válida(s)")
                        except tesseract_config.TesseractIndisponivelError as ex:
                            # Sem "será convertido inteiro": a conversão deste
                            # PDF vai falhar com a mesma mensagem, em vermelho.
                            analise = AnaliseArquivo(caminho=caminho, erro=descrever_erro(ex))
                        except Exception as ex:
                            msg = (f"[AVISO] {nome}: não foi possível pré-analisar as páginas "
                                   f"para oferecer seleção ({descrever_erro(ex)}); será convertido inteiro.")
                            add_log(msg, "orange")
                            avisos_iniciais.append(msg)
                            analise = AnaliseArquivo(caminho=caminho, erro=descrever_erro(ex))
                        analises.append(analise)
                    progress_bar.value = 1.0
                    page.update()
                except Exception as ex:
                    add_log(f"[ERRO] {descrever_erro(ex)}", "red")
                    process_btn.disabled = False
                    page.update()
                    return

                if not deve_mostrar_dialogo(analises):
                    do_run()
                    return
                mostrar_selecao_varios(analises)

            threading.Thread(target=analisar, daemon=True).start()

        def mostrar_selecao_varios(analises):
            checkboxes = []
            controles = [ft.Text("Mais de uma nota válida encontrada. Marque as notas que deseja converter:")]
            for grupo in montar_grupos(analises):
                controles.append(ft.Text(grupo["titulo"], weight=ft.FontWeight.BOLD))
                for item in grupo["itens"]:
                    cb = ft.Checkbox(label=item["rotulo"], value=item["marcado"])
                    cb.data = item["data"]  # (caminho, pagina)
                    checkboxes.append(cb)
                    controles.append(cb)
            fora = nao_selecionaveis(analises)
            if fora:
                controles.append(ft.Text(
                    "Convertidos inteiros (sem seleção): " + ", ".join(a.nome for a in fora),
                    italic=True, size=12,
                ))

            def fechar():
                dialog.open = False
                page.update()

            def converter_selecionadas(e):
                marcados = [cb.data for cb in checkboxes if cb.value]
                if not marcados:
                    page.snack_bar = ft.SnackBar(ft.Text("Selecione ao menos uma nota."))
                    page.snack_bar.open = True
                    page.update()
                    return
                pdf_files, mapa, ignorados = montar_paginas_por_arquivo(files_to_check, analises, marcados)
                for f in ignorados:
                    avisos_iniciais.append(f"[AVISO] {os.path.basename(f)} IGNORADO (nenhuma nota marcada na seleção).")
                fechar()
                do_run(lote=(pdf_files, mapa))

            def alternar_todas(e):
                marcar = not all(cb.value for cb in checkboxes)
                for cb in checkboxes:
                    cb.value = marcar
                page.update()

            def converter_todas(e):
                fechar()
                do_run()

            def cancelar(e):
                fechar()
                process_btn.disabled = False
                progress_bar.visible = False
                status_text.value = "Seleção cancelada."
                add_log("[*] Seleção cancelada: nenhum arquivo foi convertido.", "orange")

            acoes = ft.Row(
                [
                    ft.ElevatedButton(
                        "Converter selecionadas", icon=ft.icons.CHECK,
                        on_click=converter_selecionadas, bgcolor=ft.colors.GREEN_700,
                    ),
                    ft.TextButton("Marcar/limpar todas", on_click=alternar_todas),
                    ft.TextButton("Converter todas as válidas", on_click=converter_todas),
                    ft.TextButton("Cancelar", on_click=cancelar),
                ],
                wrap=True,
            )
            # Altura SEMPRE explícita, com teto e scroll (ver o comentário de
            # 2026-09-16 no fluxo de arquivo único: `height=None` colapsa o
            # AlertDialog no Flet desktop).
            col_content = ft.Column(
                controles + [ft.Divider(), acoes],
                tight=True,
                scroll=ft.ScrollMode.AUTO,
            )
            dialog = ft.AlertDialog(
                modal=True,
                title=ft.Text("Selecionar notas para conversão (vários PDFs)"),
                content=ft.Container(
                    content=col_content,
                    height=altura_dialogo(analises),
                    width=LARGURA_DIALOGO,
                ),
            )
            page.overlay.append(dialog)
            dialog.open = True
            page.update()

        def analisar_e_rodar():
            if not is_contrato and len(files_to_check) > 1:
                analisar_varios()
                return
            # Verifica se é um único arquivo PDF com múltiplas páginas
            if not is_contrato and arquivo_unico:
                from src.extractors.pdf_extractor import SPPdfExtractor
                try:
                    # PDF protegido: lê da cópia temporária desprotegida (apagada ao sair do bloco).
                    with pdf_desprotegido(files_to_check[0], senhas.get(files_to_check[0])) as pdf_legivel:
                        extractor = SPPdfExtractor(pdf_legivel)
                        nfse_list = extractor.parse_multiple()
                        invalid_pages = getattr(extractor, 'invalid_pages', [])

                    # Opção CT-e OS: avisos e seleção de páginas só dos DACTE OS
                    # (as demais páginas serão ignoradas e logadas pela conversão).
                    nfse_list, _ = separar_por_formato(nfse_list, format_dropdown.value)

                    msgs = [f"Pág {p['page']}: {p['reason']}" for p in invalid_pages]
                    for n in nfse_list:
                        if n.avisos:
                            pag = f"Pág {n.pagina_origem}" if n.pagina_origem else f"Nota {n.numero}"
                            msgs.append(f"{pag}: {'; '.join(n.avisos)}")

                    if msgs:
                        page.snack_bar = ft.SnackBar(
                            ft.Text("Atenção: " + " | ".join(msgs)),
                            bgcolor=ft.colors.ORANGE_800
                        )
                        page.snack_bar.open = True
                        page.update()
                
                    if len(nfse_list) > 1:
                        def on_dialog_close(e, sel_pages=None):
                            dialog.open = False
                            page.update()
                            do_run(selected_pages=sel_pages)

                        # Uma checkbox por nota válida, rotulada com a PÁGINA REAL do
                        # PDF (n.pagina_origem) + o número da nota. Multisseleção
                        # permite escolher páginas alternadas (ex.: 1, 3 e 6) e
                        # converter só elas — o filtro run_conversion(selected_pages=)
                        # já suporta lista arbitrária.
                        page_checkboxes = []
                        for n in nfse_list:
                            cb = ft.Checkbox(label=f"Página {n.pagina_origem} — Nota {n.numero}", value=False)
                            cb.data = n.pagina_origem
                            page_checkboxes.append(cb)

                        def converter_selecionadas(e):
                            sel = sorted({cb.data for cb in page_checkboxes if cb.value})
                            if not sel:
                                page.snack_bar = ft.SnackBar(ft.Text("Selecione ao menos uma página."))
                                page.snack_bar.open = True
                                page.update()
                                return
                            on_dialog_close(e, sel)

                        def alternar_todas(e):
                            marcar = not all(cb.value for cb in page_checkboxes)
                            for cb in page_checkboxes:
                                cb.value = marcar
                            page.update()

                        acoes = ft.Row(
                            [
                                ft.ElevatedButton(
                                    "Converter selecionadas", icon=ft.icons.CHECK,
                                    on_click=converter_selecionadas, bgcolor=ft.colors.GREEN_700,
                                ),
                                ft.TextButton("Marcar/limpar todas", on_click=alternar_todas),
                                ft.TextButton(
                                    "Converter todas as válidas",
                                    on_click=lambda e: on_dialog_close(e, None),
                                ),
                            ],
                            wrap=True,
                        )

                        # Achado real 2026-09-16 (PDF "STAUMMAQ - SCAN.pdf", 8 notas
                        # válidas): a tela de seleção de páginas não aparecia para
                        # PDFs com poucas notas (<=8), só para os com muitas (>8) —
                        # exatamente os dois casos em que `height` do Container ficava
                        # `None` (sem seleção) x `420` (fixo). Suspeita: `height=None`
                        # dentro de um `AlertDialog` deixa a Column sem altura limitada
                        # para o layout engine calcular no backend desktop do Flet,
                        # colapsando o diálogo a altura zero/invisível em vez de
                        # dimensionar pelo conteúdo. Corrigido dando SEMPRE uma altura
                        # explícita (escalada pela quantidade de notas, com piso e teto)
                        # em vez de deixar `None` para listas curtas.
                        altura_conteudo = min(420, max(160, 90 + 36 * len(nfse_list)))
                        col_content = ft.Column(
                            [ft.Text("O PDF possui mais de uma nota válida. Marque as páginas que deseja converter:")]
                            + page_checkboxes
                            + [ft.Divider(), acoes],
                            tight=True,
                            scroll=ft.ScrollMode.AUTO,
                        )
                        dialog = ft.AlertDialog(
                            title=ft.Text("Selecionar páginas para conversão"),
                            content=ft.Container(
                                content=col_content,
                                height=altura_conteudo,
                                width=380,
                            ),
                        )
                        page.overlay.append(dialog)
                        dialog.open = True
                        page.update()
                        return
                except tesseract_config.TesseractIndisponivelError:
                    # PDF escaneado sem Tesseract: `do_run()` falha com a
                    # mensagem clara ([ERRO] no log); não há o que pré-analisar.
                    pass
                except Exception as ex:
                    # Antes: `pass` silencioso — qualquer exceção na pré-checagem
                    # (ex.: falha de OCR ao pré-analisar o PDF) fazia a tela de
                    # seleção de páginas nunca aparecer, SEM nenhum aviso, e o
                    # usuário só via o PDF ser convertido inteiro sem chance de
                    # escolher páginas — indistinguível de "não tem mais de uma
                    # nota válida" (achado real 2026-09-16, PDF "STAUMMAQ - SCAN.pdf",
                    # 8 páginas). Agora loga o erro real para o usuário poder
                    # diagnosticar, e o fluxo continua para `do_run()` (conversão
                    # completa, sem seleção) como já fazia.
                    add_log(f"[AVISO] Não foi possível pré-analisar as páginas do PDF para oferecer seleção: {ex}", "orange")

            do_run()

        def apos_senhas(coletor):
            if coletor.cancelado:
                status_text.value = "Processamento cancelado."
                add_log("[*] Processamento cancelado: nenhum arquivo foi convertido.", "orange")
                return
            senhas.update(coletor.senhas)
            if coletor.pulados:
                pulados.extend(coletor.pulados)
                for f in coletor.pulados:
                    avisos_iniciais.append(f"[AVISO] {os.path.basename(f)} PULADO (protegido por senha, senha não informada).")
                files_to_check[:] = [f for f in files_to_check if f not in coletor.pulados]
            if not files_to_check:
                status_text.value = "Nenhum arquivo para converter."
                add_log("[*] Nenhum arquivo restante para converter.", "orange")
                return
            analisar_e_rodar()

        protegidos = [] if is_contrato else [f for f in files_to_check if pdf_protegido(f)]
        if protegidos:
            pedir_senhas(protegidos, len(files_to_check), apos_senhas)
        else:
            analisar_e_rodar()

    process_btn = ft.ElevatedButton(
        "Iniciar Conversão",
        icon=ft.icons.PLAY_ARROW,
        on_click=start_processing,
        style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=8))
    )

    # ---------------------------------------------------------------
    # Layout
    # ---------------------------------------------------------------
    page.add(
        ft.Column([
            ft.Text("Conversor NFS-e / Contratos", size=24, weight=ft.FontWeight.BOLD),
            aviso_tesseract,
            ft.Divider(),
            ft.Row([format_dropdown]),
            pdf_panel,
            output_contrato_panel,
            contrato_panel,
            ft.Container(height=8),
            process_btn,
            ft.Divider(),
            status_text,
            progress_bar,
            ft.Container(
                content=log_area,
                border=ft.border.all(1, ft.colors.WHITE24),
                border_radius=8,
                expand=True,
                bgcolor=ft.colors.BLACK12,
                height=160,
            ),
            ft.Row(
                [ft.Text(f"v{APP_VERSION}", color="white38", size=11),
                 btn_verificar_atualizacoes,
                 update_status_text],
                alignment=ft.MainAxisAlignment.END,
                spacing=12,
            ),
        ], expand=True, scroll=ft.ScrollMode.AUTO)
    )

if __name__ == "__main__":
    ft.app(target=main)
