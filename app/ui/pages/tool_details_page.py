import customtkinter as ctk

from app.core.theme import ACTION_COLORS, COLORS, STATUS_COLORS
from app.models.enums import InstallState
from app.models.tool import ToolDefinition
from app.ui.icon_cache import get_icon
from app.ui.widgets.tool_card import STATUS_LABELS


# NOTA: nao esta ligado a app.py/bootstrap.py - foi substituido pelo dialogo
# ToolDetailDialog (janela popup). Fica aqui mas parece nao estar em uso.
class ToolDetailsPage(ctk.CTkFrame):
    def __init__(
        self,
        master,
        on_toggle_favorite,
        on_install,
        on_open,
        on_update,
        on_uninstall,
    ) -> None:
        super().__init__(
            master,
            fg_color=COLORS["surface_alt"],
            corner_radius=8,
            border_width=1,
            border_color=COLORS["border"],
        )
        self.on_toggle_favorite = on_toggle_favorite
        self.on_install = on_install
        self.on_open = on_open
        self.on_update = on_update
        self.on_uninstall = on_uninstall
        self.grid_columnconfigure(1, weight=1)

        self._current_tool_id: str | None = None
        self._built = False

        self._empty_label = ctk.CTkLabel(
            self,
            text="Seleciona uma ferramenta para ver detalhes.",
            text_color=COLORS["muted"],
            wraplength=300,
        )

    def set_tool(self, tool: ToolDefinition | None) -> None:
        if tool is None:
            if self._built:
                self._teardown()
            self._empty_label.grid(row=0, column=0, sticky="ew", padx=14, pady=20)
            self._current_tool_id = None
            return

        self._empty_label.grid_forget()

        if not self._built or tool.tool_id != self._current_tool_id:
            self._build(tool)
            self._current_tool_id = tool.tool_id

        self._refresh(tool)

    def _teardown(self) -> None:
        for child in self.winfo_children():
            if child is not self._empty_label:
                child.destroy()
        self._built = False

    def _build(self, tool: ToolDefinition) -> None:
        if self._built:
            self._teardown()

        icon_image = get_icon(tool.tool_id, size=44)
        self.icon_label = ctk.CTkLabel(
            self,
            text="" if icon_image else tool.icon,
            image=icon_image,
            width=58,
            height=58,
            fg_color=COLORS["surface_warm"],
            corner_radius=8,
            text_color=COLORS["accent_alt"],
            font=ctk.CTkFont(size=16, weight="bold"),
        )
        self.icon_label.grid(row=0, column=0, sticky="nw", padx=14, pady=14)

        self.title_label = ctk.CTkLabel(
            self,
            text=tool.name,
            anchor="w",
            font=ctk.CTkFont(size=21, weight="bold"),
            text_color=COLORS["text"],
        )
        self.title_label.grid(row=0, column=1, sticky="ew", padx=(0, 14), pady=(14, 0))

        self.publisher_label = ctk.CTkLabel(
            self,
            text=f"{tool.publisher} | {tool.category}",
            anchor="w",
            text_color=COLORS["muted"],
        )
        self.publisher_label.grid(row=1, column=1, sticky="ew", padx=(0, 14), pady=(0, 8))

        self.status_label = ctk.CTkLabel(
            self,
            corner_radius=8,
            padx=10,
            pady=5,
            text_color="#101114",
            font=ctk.CTkFont(size=12, weight="bold"),
        )
        self.status_label.grid(row=2, column=0, sticky="w", padx=14)

        self.progress_bar = ctk.CTkProgressBar(self, height=7, fg_color=COLORS["surface_soft"])
        self.progress_bar.grid(row=2, column=1, sticky="ew", padx=(0, 14))

        self.description_label = ctk.CTkLabel(
            self,
            text=tool.description,
            justify="left",
            anchor="w",
            wraplength=320,
            text_color=COLORS["muted"],
        )
        self.description_label.grid(row=3, column=0, columnspan=2, sticky="ew", padx=14, pady=(12, 8))

        self.detail_label = ctk.CTkLabel(
            self,
            justify="left",
            anchor="w",
            wraplength=330,
            text_color=COLORS["subtle"],
            font=ctk.CTkFont(size=12),
        )
        self.detail_label.grid(row=4, column=0, columnspan=2, sticky="ew", padx=14, pady=(0, 12))

        actions = ctk.CTkFrame(self, fg_color="transparent")
        actions.grid(row=5, column=0, columnspan=2, sticky="ew", padx=14, pady=(0, 14))
        for column in range(3):
            actions.grid_columnconfigure(column, weight=1)

        self.favorite_button = self._button(actions, 0, lambda: self.on_toggle_favorite(tool.tool_id), text="Favoritar")
        self.open_button = self._button(actions, 1, lambda: self.on_open(tool.tool_id), palette="open", text="Abrir")
        self.update_button = self._button(
            actions, 2, lambda: self.on_update(tool.tool_id), palette="update", text="Atualizar"
        )
        self.install_button = self._button(
            actions, 3, lambda: self.on_install(tool.tool_id), palette="install", text="Instalar"
        )
        self.uninstall_button = self._button(
            actions, 4, lambda: self.on_uninstall(tool.tool_id), palette="uninstall", text="Remover"
        )

        self._built = True

    def _refresh(self, tool: ToolDefinition) -> None:
        status_color = STATUS_COLORS[tool.status.value]
        self.status_label.configure(text=STATUS_LABELS[tool.status], fg_color=status_color)
        self.progress_bar.configure(progress_color=status_color)
        self.progress_bar.set(tool.progress)

        details = [
            f"Package: {tool.winget_id or 'metodo alternativo'}",
            f"Tags: {', '.join(tool.tags[:6]) if tool.tags else 'sem tags'}",
            f"Estado: {tool.last_message or STATUS_LABELS[tool.status]}",
        ]
        self.detail_label.configure(text="\n".join(details))

        installed = bool(tool.installed) or tool.status in {InstallState.INSTALLED, InstallState.SUCCESS}
        busy = tool.status in {InstallState.QUEUED, InstallState.INSTALLING}

        self.favorite_button.configure(text="Favorito" if tool.favorite else "Favoritar")
        self.open_button.configure(state="normal" if installed and not busy else "disabled")
        self.update_button.configure(state="normal" if installed and not busy else "disabled")
        self.uninstall_button.configure(state="normal" if installed and not busy else "disabled")
        self.install_button.configure(state="normal" if not installed and not busy else "disabled")

    def _button(self, master, column: int, command, text: str, palette: str = "neutral") -> ctk.CTkButton:
        colors = ACTION_COLORS[palette]
        button = ctk.CTkButton(
            master,
            text=text,
            height=32,
            corner_radius=8,
            fg_color=colors["fg"],
            hover_color=colors["hover"],
            text_color=colors["text"],
            command=command,
        )
        button.grid(row=column // 3, column=column % 3, sticky="ew", padx=3, pady=3)
        return button
