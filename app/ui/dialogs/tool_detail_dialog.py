import webbrowser

import customtkinter as ctk

from app.core.formatting import describe_download_detail
from app.core.theme import ACTION_COLORS, CATEGORY_COLORS, COLORS, STATUS_COLORS
from app.models.enums import InstallMethodType, InstallState
from app.models.tool import ToolDefinition
from app.services.system.launcher import resolve_launch_target
from app.ui.icon_cache import get_icon
from app.ui.widgets.tool_card import STATUS_LABELS

_METHOD_LABELS = {
    InstallMethodType.WINGET: "Winget",
    InstallMethodType.CHOCO: "Chocolatey",
    InstallMethodType.URL: "Link direto (abre o browser)",
    InstallMethodType.POWERSHELL: "Script PowerShell",
    InstallMethodType.BATCH: "Script batch",
    InstallMethodType.LOCAL: "Instalador local",
}


class ToolDetailDialog(ctk.CTkToplevel):
    """Janela de detalhe completo de uma ferramenta, atualizada em tempo real."""

    def __init__(
        self,
        master,
        tool: ToolDefinition,
        on_toggle_favorite,
        on_install,
        on_open,
        on_update,
        on_uninstall,
        get_active_task=None,
    ) -> None:
        super().__init__(master)
        self.tool_id = tool.tool_id
        self.on_toggle_favorite = on_toggle_favorite
        self.on_install = on_install
        self.on_open = on_open
        self.on_update = on_update
        self.on_uninstall = on_uninstall
        self.get_active_task = get_active_task

        # Localizacao do executavel so e pesquisada uma vez (varre registo +
        # atalhos do Menu Iniciar) e fica em cache; None = ainda nao tentado.
        self._location_checked = False
        self._location_text = "-"

        self.title(tool.name)
        self.geometry("480x640")
        self.minsize(420, 520)
        self.configure(fg_color=COLORS["surface"])
        self.transient(master)
        self.grab_set()

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(5, weight=1)

        self._build(tool)
        self.after(10, self._center_on_master)

    def _build(self, tool: ToolDefinition) -> None:
        category_color = CATEGORY_COLORS.get(tool.category, COLORS["accent_alt"])
        icon_image = get_icon(tool.tool_id, size=56)

        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", padx=22, pady=(22, 10))
        header.grid_columnconfigure(1, weight=1)

        self.icon_label = ctk.CTkLabel(
            header,
            text="" if icon_image else tool.icon,
            image=icon_image,
            width=64,
            height=64,
            corner_radius=12,
            fg_color=COLORS["surface_warm"],
            text_color=category_color,
            font=ctk.CTkFont(size=15, weight="bold"),
        )
        self.icon_label.grid(row=0, column=0, rowspan=2, sticky="nw", padx=(0, 14))

        self.name_label = ctk.CTkLabel(
            header,
            text=tool.name,
            anchor="w",
            font=ctk.CTkFont(size=22, weight="bold"),
            text_color=COLORS["text"],
        )
        self.name_label.grid(row=0, column=1, sticky="ew")

        self.meta_label = ctk.CTkLabel(
            header,
            text=f"{tool.publisher} · {tool.category}",
            anchor="w",
            text_color=COLORS["muted"],
            font=ctk.CTkFont(size=13),
        )
        self.meta_label.grid(row=1, column=1, sticky="ew", pady=(2, 0))

        status_row = ctk.CTkFrame(self, fg_color="transparent")
        status_row.grid(row=1, column=0, sticky="ew", padx=22, pady=(0, 4))

        self.status_badge = ctk.CTkLabel(
            status_row,
            corner_radius=8,
            padx=10,
            pady=4,
            text_color="#101114",
            font=ctk.CTkFont(size=12, weight="bold"),
        )
        self.status_badge.grid(row=0, column=0, sticky="w")

        if tool.featured:
            featured_badge = ctk.CTkLabel(
                status_row,
                text="Destaque",
                corner_radius=8,
                padx=10,
                pady=4,
                fg_color=COLORS["accent_alt"],
                text_color="#231a04",
                font=ctk.CTkFont(size=11, weight="bold"),
            )
            featured_badge.grid(row=0, column=1, padx=(8, 0))

        progress_area = ctk.CTkFrame(self, fg_color="transparent")
        progress_area.grid(row=2, column=0, sticky="ew", padx=22, pady=(4, 14))
        progress_area.grid_columnconfigure(0, weight=1)

        self.progress_bar = ctk.CTkProgressBar(progress_area, height=6, fg_color=COLORS["surface_soft"])
        self.progress_bar.grid(row=0, column=0, sticky="ew")

        self.progress_detail_label = ctk.CTkLabel(
            progress_area,
            text="",
            anchor="w",
            text_color=COLORS["muted"],
            font=ctk.CTkFont(size=11),
        )
        self.progress_detail_label.grid(row=1, column=0, sticky="ew", pady=(4, 0))

        self.description_label = ctk.CTkLabel(
            self,
            text=tool.description,
            justify="left",
            anchor="w",
            wraplength=430,
            text_color=COLORS["text"],
            font=ctk.CTkFont(size=13),
        )
        self.description_label.grid(row=3, column=0, sticky="ew", padx=22, pady=(0, 14))

        info_box = ctk.CTkFrame(self, fg_color=COLORS["surface_alt"], corner_radius=8)
        info_box.grid(row=4, column=0, sticky="ew", padx=22, pady=(0, 14))
        info_box.grid_columnconfigure(1, weight=1)

        method = tool.primary_method
        method_label = _METHOD_LABELS.get(method.type, method.type.value) if method else "sem metodo"

        self._info_rows: dict[str, ctk.CTkLabel] = {}
        self._add_info_row(info_box, 0, "Metodo", method_label)
        self._add_info_row(info_box, 1, "Versao", self._describe_version(tool))
        self._add_info_row(info_box, 2, "Update", self._describe_update(tool))
        self._add_info_row(info_box, 3, "Local", self._describe_location(tool))
        self._add_info_row(info_box, 4, "Package", tool.winget_id or "metodo alternativo")
        self._add_info_row(info_box, 5, "Tags", ", ".join(tool.tags) if tool.tags else "sem tags")
        self._add_info_row(info_box, 6, "Site", tool.homepage or "sem site associado")
        self._add_info_row(info_box, 7, "Estado", tool.last_message or "")

        spacer = ctk.CTkFrame(self, fg_color="transparent")
        spacer.grid(row=5, column=0, sticky="nsew")

        actions = ctk.CTkFrame(self, fg_color="transparent")
        actions.grid(row=6, column=0, sticky="ew", padx=22, pady=(0, 12))
        for column in range(3):
            actions.grid_columnconfigure(column, weight=1)

        self.favorite_button = self._button(
            actions, 0, lambda: self.on_toggle_favorite(tool.tool_id), text="Favoritar"
        )
        self.open_button = self._button(
            actions, 1, lambda: self.on_open(tool.tool_id), palette="open", text="Abrir"
        )
        self.site_button = self._button(
            actions, 2, lambda: self._open_homepage(tool.homepage), palette="neutral", text="Site oficial"
        )
        self.update_button = self._button(
            actions, 3, lambda: self.on_update(tool.tool_id), palette="update", text="Atualizar"
        )
        self.install_button = self._button(
            actions, 4, lambda: self.on_install(tool.tool_id), palette="install", text="Instalar"
        )
        self.uninstall_button = self._button(
            actions, 5, lambda: self.on_uninstall(tool.tool_id), palette="uninstall", text="Remover"
        )

        close_button = ctk.CTkButton(
            self,
            text="Fechar",
            height=34,
            corner_radius=8,
            fg_color=COLORS["surface_soft"],
            hover_color=COLORS["surface_alt"],
            text_color=COLORS["text"],
            command=self.destroy,
        )
        close_button.grid(row=7, column=0, padx=22, pady=(0, 22))

        self.refresh(tool)

    def _add_info_row(self, master, row: int, label: str, value: str) -> None:
        key_label = ctk.CTkLabel(
            master,
            text=label,
            anchor="nw",
            width=70,
            text_color=COLORS["subtle"],
            font=ctk.CTkFont(size=11, weight="bold"),
        )
        key_label.grid(row=row, column=0, sticky="nw", padx=(12, 6), pady=(10 if row == 0 else 3, 3))

        value_label = ctk.CTkLabel(
            master,
            text=value,
            anchor="w",
            justify="left",
            wraplength=300,
            text_color=COLORS["text"],
            font=ctk.CTkFont(size=11),
        )
        value_label.grid(row=row, column=1, sticky="ew", padx=(0, 12), pady=(10 if row == 0 else 3, 3))
        self._info_rows[label] = value_label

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

    def _open_homepage(self, homepage: str | None) -> None:
        if homepage:
            webbrowser.open(homepage)

    def refresh(self, tool: ToolDefinition | None) -> None:
        if tool is None or tool.tool_id != self.tool_id:
            return

        status_color = STATUS_COLORS[tool.status.value]
        self.status_badge.configure(text=STATUS_LABELS[tool.status], fg_color=status_color)
        self.progress_bar.configure(progress_color=status_color)
        self.progress_bar.set(tool.progress)

        self._info_rows["Estado"].configure(text=tool.last_message or STATUS_LABELS[tool.status])
        self._info_rows["Versao"].configure(text=self._describe_version(tool))
        self._info_rows["Update"].configure(text=self._describe_update(tool))
        self._info_rows["Local"].configure(text=self._describe_location(tool))

        task = self.get_active_task(tool.tool_id) if self.get_active_task else None
        if task is not None and task.state == InstallState.INSTALLING:
            self.progress_detail_label.configure(
                text=describe_download_detail(task.downloaded_bytes, task.total_bytes, task.speed_bps)
            )
        else:
            self.progress_detail_label.configure(text="")

        installed = bool(tool.installed) or tool.status in {InstallState.INSTALLED, InstallState.SUCCESS}
        busy = tool.status in {InstallState.QUEUED, InstallState.INSTALLING}

        self.favorite_button.configure(text="Favorito" if tool.favorite else "Favoritar")
        self.open_button.configure(state="normal" if installed and not busy else "disabled")
        self.site_button.configure(state="normal" if tool.homepage else "disabled")
        self.update_button.configure(state="normal" if installed and not busy else "disabled")
        self.uninstall_button.configure(state="normal" if installed and not busy else "disabled")
        self.install_button.configure(state="normal" if not installed and not busy else "disabled")

    @staticmethod
    def _describe_version(tool: ToolDefinition) -> str:
        if tool.installed_version:
            return tool.installed_version
        if tool.installed:
            return "instalado (versao desconhecida)"
        return "nao instalado"

    @staticmethod
    def _describe_update(tool: ToolDefinition) -> str:
        if tool.status == InstallState.UPDATE_AVAILABLE and tool.available_version:
            return f"{tool.available_version} disponivel"
        if tool.installed:
            return "ja na versao mais recente"
        return "-"

    def _describe_location(self, tool: ToolDefinition) -> str:
        if not tool.installed:
            self._location_checked = False
            return "-"

        # So pesquisa registo/atalhos uma vez por instalacao detetada - e uma
        # operacao de I/O, nao vale a pena repetir a cada refresh.
        if not self._location_checked:
            target = resolve_launch_target(tool)
            self._location_text = str(target) if target else "nao encontrado no sistema"
            self._location_checked = True
        return self._location_text

    def _center_on_master(self) -> None:
        self.update_idletasks()
        master = self.master
        x = master.winfo_rootx() + max(0, (master.winfo_width() - self.winfo_width()) // 2)
        y = master.winfo_rooty() + max(0, (master.winfo_height() - self.winfo_height()) // 2)
        self.geometry(f"+{x}+{y}")
