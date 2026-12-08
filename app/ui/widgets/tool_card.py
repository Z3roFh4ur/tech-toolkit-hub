import customtkinter as ctk

from app.core.theme import ACTION_COLORS, CATEGORY_COLORS, COLORS, STATUS_COLORS
from app.models.enums import InstallState
from app.models.tool import ToolDefinition
from app.ui.icon_cache import get_icon


# Texto mostrado no badge de estado (usado aqui e no dialogo de detalhe).
STATUS_LABELS = {
    InstallState.UNKNOWN: "Desconhecido",
    InstallState.AVAILABLE: "Nao instalado",
    InstallState.INSTALLED: "Instalado",
    InstallState.UPDATE_AVAILABLE: "Atualizacao",
    InstallState.QUEUED: "Na fila",
    InstallState.INSTALLING: "Em instalacao",
    InstallState.SUCCESS: "Instalado",
    InstallState.FAILED: "Erro",
    InstallState.UNSUPPORTED: "Manual",
}

_DESCRIPTION_LIMIT = 92


# Corta a descricao para nao rebentar o layout do cartao.
def _truncate(text: str, limit: int) -> str:
    if len(text) <= limit:
        return text
    return text[: limit - 1].rstrip() + "…"


# Cartao de uma ferramenta no catalogo. Widgets criados uma vez; refresh() so
# atualiza o que mudou (ver assinatura em refresh), para nao piscar a redesenhar.
class ToolCard(ctk.CTkFrame):
    def __init__(
        self,
        master,
        tool: ToolDefinition,
        selected: bool,
        on_toggle_favorite,
        on_toggle_selection,
        on_install,
        on_show_details,
        on_open,
        on_update,
        on_uninstall,
    ) -> None:
        super().__init__(
            master,
            fg_color=COLORS["surface_alt"],
            corner_radius=10,
            border_width=1,
            border_color=COLORS["border"],
        )
        self.tool_id = tool.tool_id
        self.grid_columnconfigure(1, weight=1)

        category_color = CATEGORY_COLORS.get(tool.category, COLORS["accent_alt"])
        icon_image = get_icon(tool.tool_id, size=36)

        self.icon_button = ctk.CTkButton(
            self,
            text="" if icon_image else tool.icon,
            image=icon_image,
            width=46,
            height=46,
            corner_radius=10,
            fg_color=COLORS["surface_warm"],
            hover_color=COLORS["surface_warm"],
            text_color=category_color,
            border_width=2,
            border_color=category_color,
            font=ctk.CTkFont(size=12, weight="bold"),
            command=lambda: on_show_details(tool.tool_id),
        )
        self.icon_button.grid(row=0, column=0, rowspan=2, sticky="nw", padx=(10, 8), pady=(10, 0))

        title_row = ctk.CTkFrame(self, fg_color="transparent")
        title_row.grid(row=0, column=1, sticky="ew", padx=(0, 10), pady=(10, 0))
        title_row.grid_columnconfigure(0, weight=1)

        name = ctk.CTkButton(
            title_row,
            text=tool.name,
            anchor="w",
            height=22,
            fg_color="transparent",
            hover_color=COLORS["surface_soft"],
            text_color=COLORS["text"],
            font=ctk.CTkFont(size=14, weight="bold"),
            command=lambda: on_show_details(tool.tool_id),
        )
        name.grid(row=0, column=0, sticky="ew")

        self.favorite_button = ctk.CTkButton(
            title_row,
            text="",
            width=30,
            height=26,
            corner_radius=8,
            font=ctk.CTkFont(size=13),
            command=lambda: on_toggle_favorite(tool.tool_id),
        )
        self.favorite_button.grid(row=0, column=1, padx=(6, 0))

        meta = ctk.CTkLabel(
            self,
            text=f"{tool.publisher} · {tool.category}",
            text_color=COLORS["muted"],
            anchor="w",
            font=ctk.CTkFont(size=11),
        )
        meta.grid(row=1, column=1, sticky="ew", padx=(0, 10))

        description = ctk.CTkLabel(
            self,
            text=_truncate(tool.description, _DESCRIPTION_LIMIT),
            justify="left",
            anchor="w",
            wraplength=260,
            text_color=COLORS["muted"],
            font=ctk.CTkFont(size=11),
        )
        description.grid(row=2, column=0, columnspan=2, sticky="ew", padx=12, pady=(8, 8))

        status_row = ctk.CTkFrame(self, fg_color="transparent")
        status_row.grid(row=3, column=0, columnspan=2, sticky="ew", padx=12, pady=(0, 6))
        status_row.grid_columnconfigure(0, weight=1)

        self.status_badge = ctk.CTkLabel(
            status_row,
            text="",
            corner_radius=8,
            padx=9,
            pady=3,
            text_color="#101114",
            font=ctk.CTkFont(size=10, weight="bold"),
        )
        self.status_badge.grid(row=0, column=0, sticky="w")

        self.progress = ctk.CTkProgressBar(
            self,
            height=5,
            fg_color=COLORS["surface_soft"],
        )
        self.progress.grid(row=4, column=0, columnspan=2, sticky="ew", padx=12, pady=(0, 8))

        action_row = ctk.CTkFrame(self, fg_color="transparent")
        action_row.grid(row=5, column=0, columnspan=2, sticky="ew", padx=12, pady=(0, 10))
        action_row.grid_columnconfigure(3, weight=1)

        self.checkbox = ctk.CTkCheckBox(
            action_row,
            text="",
            width=20,
            checkbox_width=18,
            checkbox_height=18,
            onvalue=True,
            offvalue=False,
            fg_color=COLORS["accent"],
            hover_color=COLORS["selection"],
            command=lambda: on_toggle_selection(tool.tool_id),
        )
        self.checkbox.grid(row=0, column=0, sticky="w")

        self.open_button = self._action_button(
            action_row, "Abrir", 1, lambda: on_open(tool.tool_id), "open"
        )
        self.update_button = self._action_button(
            action_row, "Update", 2, lambda: on_update(tool.tool_id), "update"
        )
        self.install_button = self._primary_button(action_row, lambda: on_install(tool.tool_id))
        self.uninstall_button = self._action_button(
            action_row, "Remover", 5, lambda: on_uninstall(tool.tool_id), "uninstall"
        )

        self._last_signature: tuple | None = None
        self.refresh(tool, selected)

    def refresh(self, tool: ToolDefinition, selected: bool) -> None:
        # So redesenha se algo relevante mudou desde a ultima chamada.
        signature = (tool.status, round(tool.progress, 3), tool.favorite, selected, bool(tool.installed))
        if signature == self._last_signature:
            return
        self._last_signature = signature

        self.configure(border_color=COLORS["accent"] if selected else COLORS["border"])

        self.favorite_button.configure(
            text="★" if tool.favorite else "☆",
            fg_color=COLORS["accent"] if tool.favorite else COLORS["surface_soft"],
            hover_color=COLORS["selection"],
            text_color="#0b1611" if tool.favorite else COLORS["text"],
        )

        status_color = STATUS_COLORS[tool.status.value]
        self.status_badge.configure(text=STATUS_LABELS[tool.status], fg_color=status_color)
        self.progress.configure(progress_color=status_color)
        self.progress.set(tool.progress)

        if self.checkbox.get() != selected:
            if selected:
                self.checkbox.select()
            else:
                self.checkbox.deselect()

        installed = bool(tool.installed) or tool.status in {InstallState.INSTALLED, InstallState.SUCCESS}
        busy = tool.status in {InstallState.QUEUED, InstallState.INSTALLING}

        self.open_button.configure(state="normal" if installed and not busy else "disabled")
        self.update_button.configure(state="normal" if installed and not busy else "disabled")
        self.uninstall_button.configure(state="normal" if installed and not busy else "disabled")
        self.install_button.configure(
            text="Instalado" if installed else ("A instalar" if busy else "Instalar"),
            state="disabled" if installed or busy else "normal",
        )

    def _action_button(self, master, text: str, column: int, command, palette: str) -> ctk.CTkButton:
        colors = ACTION_COLORS[palette]
        button = ctk.CTkButton(
            master,
            text=text,
            width=64,
            height=28,
            corner_radius=7,
            font=ctk.CTkFont(size=11),
            fg_color=colors["fg"],
            hover_color=colors["hover"],
            text_color=colors["text"],
            command=command,
        )
        button.grid(row=0, column=column, sticky="e", padx=(5, 0))
        return button

    def _primary_button(self, master, command) -> ctk.CTkButton:
        colors = ACTION_COLORS["install"]
        button = ctk.CTkButton(
            master,
            text="Instalar",
            width=80,
            height=28,
            corner_radius=7,
            font=ctk.CTkFont(size=11, weight="bold"),
            fg_color=colors["fg"],
            hover_color=colors["hover"],
            text_color=colors["text"],
            command=command,
        )
        button.grid(row=0, column=4, sticky="e", padx=(5, 0))
        return button
