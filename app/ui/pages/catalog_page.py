import customtkinter as ctk

from app.core.theme import COLORS
from app.models.tool import ToolDefinition
from app.ui.widgets.tool_card import ToolCard

_CARD_MIN_WIDTH = 300  # abaixo disto, perde-se uma coluna (ver _on_configure)


# Grelha de cartoes de ferramentas, com numero de colunas responsivo a largura da janela.
class CatalogPage(ctk.CTkFrame):
    def __init__(
        self,
        master,
        on_toggle_favorite,
        on_toggle_selection,
        on_install,
        on_show_details,
        on_open,
        on_update,
        on_uninstall,
        is_selected,
    ) -> None:
        super().__init__(master, fg_color="transparent")
        self.on_toggle_favorite = on_toggle_favorite
        self.on_toggle_selection = on_toggle_selection
        self.on_install = on_install
        self.on_show_details = on_show_details
        self.on_open = on_open
        self.on_update = on_update
        self.on_uninstall = on_uninstall
        self.is_selected = is_selected

        self._tools: list[ToolDefinition] = []
        self._cards: dict[str, ToolCard] = {}
        self._empty_label: ctk.CTkLabel | None = None
        self._columns = 2
        self._configured_columns = 2
        self._last_layout_key: tuple | None = None
        self._pending_columns = self._columns
        self._resize_after_id: str | None = None

        container = ctk.CTkFrame(
            self,
            fg_color=COLORS["surface"],
            corner_radius=8,
            border_width=1,
            border_color=COLORS["border"],
        )
        container.pack(fill="both", expand=True)
        container.grid_columnconfigure(0, weight=1)
        container.grid_rowconfigure(1, weight=1)

        title = ctk.CTkLabel(
            container,
            text="Catalogo",
            font=ctk.CTkFont(size=18, weight="bold"),
            text_color=COLORS["text"],
        )
        title.grid(row=0, column=0, sticky="w", padx=16, pady=(14, 6))

        self.scroll = ctk.CTkScrollableFrame(container, fg_color="transparent")
        self.scroll.grid(row=1, column=0, sticky="nsew", padx=10, pady=(0, 10))
        for column in range(self._configured_columns):
            self.scroll.grid_columnconfigure(column, weight=1)

        self.scroll.bind("<Configure>", self._on_configure, add="+")

    # Recalcula quantas colunas cabem sempre que a area de scroll muda de tamanho.
    # So aplica 120ms depois do ultimo evento (o utilizador pode gerar dezenas de
    # <Configure> so a arrastar a borda da janela) - sem isto, cada pixel de
    # resize reposicionava todos os cartoes e piscava o ecra.
    def _on_configure(self, event) -> None:
        width = event.width
        if width < 100:
            return
        columns = max(1, width // _CARD_MIN_WIDTH)
        if columns == self._columns:
            return
        self._pending_columns = columns
        if self._resize_after_id is not None:
            self.after_cancel(self._resize_after_id)
        self._resize_after_id = self.after(120, self._apply_pending_columns)

    def _apply_pending_columns(self) -> None:
        self._resize_after_id = None
        if self._pending_columns == self._columns:
            return
        self._columns = self._pending_columns
        self._layout_cards()

    def render_tools(self, tools: list[ToolDefinition]) -> None:
        self._tools = tools
        self._layout_cards()

    # Cria cartoes novos, atualiza os existentes (ToolCard.refresh) e so reposiciona
    # tudo quando a lista/colunas mudaram - evita destruir/recriar widgets (nao pisca).
    def _layout_cards(self) -> None:
        visible_ids = {tool.tool_id for tool in self._tools}
        for tool_id, card in self._cards.items():
            if tool_id not in visible_ids:
                card.grid_remove()

        if self._columns > self._configured_columns:
            for column in range(self._configured_columns, self._columns):
                self.scroll.grid_columnconfigure(column, weight=1)
            self._configured_columns = self._columns
        elif self._columns < self._configured_columns:
            for column in range(self._columns, self._configured_columns):
                self.scroll.grid_columnconfigure(column, weight=0)

        if not self._tools:
            if self._empty_label is None:
                self._empty_label = ctk.CTkLabel(
                    self.scroll,
                    text="Nenhuma ferramenta encontrada para o filtro atual.",
                    text_color=COLORS["muted"],
                )
                self._empty_label.grid(row=0, column=0, sticky="w", padx=10, pady=12)
            return

        if self._empty_label is not None:
            self._empty_label.destroy()
            self._empty_label = None

        layout_key = (tuple(tool.tool_id for tool in self._tools), self._columns)
        reposition_all = layout_key != self._last_layout_key
        self._last_layout_key = layout_key

        for index, tool in enumerate(self._tools):
            selected = self.is_selected(tool.tool_id)

            card = self._cards.get(tool.tool_id)
            is_new = card is None
            if is_new:
                card = ToolCard(
                    self.scroll,
                    tool=tool,
                    selected=selected,
                    on_toggle_favorite=self.on_toggle_favorite,
                    on_toggle_selection=self.on_toggle_selection,
                    on_install=self.on_install,
                    on_show_details=self.on_show_details,
                    on_open=self.on_open,
                    on_update=self.on_update,
                    on_uninstall=self.on_uninstall,
                )
                self._cards[tool.tool_id] = card
            else:
                card.refresh(tool, selected)

            if reposition_all or is_new:
                row = index // self._columns
                column = index % self._columns
                card.grid(row=row, column=column, sticky="nsew", padx=8, pady=8)
