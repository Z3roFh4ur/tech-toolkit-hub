import customtkinter as ctk

from app.core.theme import COLORS


# Titulo + pesquisa + acoes em lote + filtro de estado, no topo do conteudo central.
class HeaderBar(ctk.CTkFrame):
    def __init__(
        self,
        master,
        on_search,
        on_install_selected,
        on_update_selected,
        on_uninstall_selected,
        on_refresh,
    ) -> None:
        super().__init__(
            master,
            fg_color=COLORS["surface"],
            corner_radius=8,
            border_width=1,
            border_color=COLORS["border"],
        )
        self.on_search = on_search
        self.on_install_selected = on_install_selected
        self.on_update_selected = on_update_selected
        self.on_uninstall_selected = on_uninstall_selected
        self.on_refresh = on_refresh
        self.grid_columnconfigure(0, weight=1)

        title_block = ctk.CTkFrame(self, fg_color="transparent")
        title_block.grid(row=0, column=0, sticky="w", padx=18, pady=(16, 4))

        self.title_label = ctk.CTkLabel(
            title_block,
            text="Dashboard",
            font=ctk.CTkFont(size=26, weight="bold"),
            text_color=COLORS["text"],
        )
        self.title_label.pack(anchor="w")

        self.subtitle_label = ctk.CTkLabel(
            title_block,
            text="0 resultados",
            font=ctk.CTkFont(size=13),
            text_color=COLORS["muted"],
        )
        self.subtitle_label.pack(anchor="w", pady=(4, 0))

        # Pesquisa + verificar instaladas ficam na sua propria linha, com a
        # pesquisa a esticar/encolher com a janela (sticky="ew") em vez de
        # uma largura fixa, para caber em monitores pequenos.
        search_row = ctk.CTkFrame(self, fg_color="transparent")
        search_row.grid(row=1, column=0, sticky="ew", padx=18, pady=(0, 8))
        search_row.grid_columnconfigure(0, weight=1)

        self.search_entry = ctk.CTkEntry(
            search_row,
            height=38,
            corner_radius=8,
            placeholder_text="Pesquisar por nome, tag, categoria, publisher ou package id",
            fg_color=COLORS["surface_alt"],
            border_color=COLORS["border"],
            text_color=COLORS["text"],
        )
        self.search_entry.grid(row=0, column=0, sticky="ew", padx=(0, 10))
        self.search_entry.bind("<KeyRelease>", self._handle_search)

        self.refresh_button = ctk.CTkButton(
            search_row,
            text="Verificar instaladas",
            width=160,
            height=38,
            corner_radius=8,
            fg_color=COLORS["surface_soft"],
            hover_color=COLORS["surface_alt"],
            border_width=1,
            border_color=COLORS["border"],
            command=self.on_refresh,
        )
        self.refresh_button.grid(row=0, column=1)

        # Acoes em lote ficam na linha seguinte, a dividir a largura toda em
        # partes iguais (weight=1 + sticky="ew") em vez de larguras fixas -
        # encolhem/crescem juntas com a janela sem se sobrepor nem sair do ecra.
        actions_row = ctk.CTkFrame(self, fg_color="transparent")
        actions_row.grid(row=2, column=0, sticky="ew", padx=18, pady=(0, 10))
        for column in range(3):
            actions_row.grid_columnconfigure(column, weight=1)

        self.install_button = ctk.CTkButton(
            actions_row,
            text="Instalar selecionadas",
            height=38,
            corner_radius=8,
            fg_color=COLORS["accent"],
            hover_color=COLORS["accent_alt"],
            text_color="#08231d",
            command=self.on_install_selected,
        )
        self.install_button.grid(row=0, column=0, sticky="ew", padx=(0, 6))

        self.update_selected_button = ctk.CTkButton(
            actions_row,
            text="Atualizar selecionadas",
            height=38,
            corner_radius=8,
            fg_color=COLORS["surface_soft"],
            hover_color=COLORS["warning"],
            border_width=1,
            border_color=COLORS["border"],
            text_color=COLORS["text"],
            command=self.on_update_selected,
        )
        self.update_selected_button.grid(row=0, column=1, sticky="ew", padx=6)

        self.uninstall_selected_button = ctk.CTkButton(
            actions_row,
            text="Remover selecionadas",
            height=38,
            corner_radius=8,
            fg_color=COLORS["surface_soft"],
            hover_color=COLORS["danger"],
            border_width=1,
            border_color=COLORS["border"],
            text_color=COLORS["text"],
            command=self.on_uninstall_selected,
        )
        self.uninstall_selected_button.grid(row=0, column=2, sticky="ew", padx=(6, 0))

        self.segmented = ctk.CTkSegmentedButton(
            self,
            values=["Todos", "Pendentes", "Instaladas", "Atualizacoes", "Erros"],
            selected_color=COLORS["selection"],
            selected_hover_color=COLORS["selection"],
            unselected_color=COLORS["surface_alt"],
            unselected_hover_color=COLORS["surface_soft"],
            fg_color=COLORS["surface_alt"],
            text_color=COLORS["text"],
        )
        self.segmented.grid(row=3, column=0, sticky="ew", padx=18, pady=(0, 14))
        self.segmented.set("Todos")

        self._command_bound = False
        self._last_signature: tuple | None = None

    def _handle_search(self, _event) -> None:
        self.on_search(self.search_entry.get())

    # Atualiza titulo/contadores/botoes; sai cedo se nada mudou desde a ultima chamada.
    def set_context(
        self,
        active_view: str,
        result_count: int,
        selected_count: int,
        detection_running: bool,
        status_filter: str,
        on_status_filter,
    ) -> None:
        if not self._command_bound:
            self.segmented.configure(command=on_status_filter)
            self._command_bound = True

        signature = (active_view, result_count, selected_count, detection_running, status_filter)
        if signature == self._last_signature:
            return
        self._last_signature = signature

        self.title_label.configure(text=active_view)
        suffix = " | verificacao em curso" if detection_running else ""
        self.subtitle_label.configure(
            text=f"{result_count} resultados | {selected_count} selecionadas{suffix}"
        )
        self.install_button.configure(state="normal" if selected_count else "disabled")
        self.update_selected_button.configure(state="normal" if selected_count else "disabled")
        self.uninstall_selected_button.configure(state="normal" if selected_count else "disabled")
        if self.segmented.get() != status_filter:
            self.segmented.set(status_filter)
