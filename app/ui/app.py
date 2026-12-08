import time

import customtkinter as ctk

from app.controllers.app_controller import AppController
from app.core import paths
from app.core.config import AppConfig
from app.core.events import EventBus
from app.core.theme import COLORS
from app.models.enums import InstallState
from app.services.system.elevation import is_admin, relaunch_as_admin, warn_if_insecure_location
from app.ui.dialogs.confirm_dialog import ConfirmDialog
from app.ui.dialogs.tool_detail_dialog import ToolDetailDialog
from app.ui.layout.header import HeaderBar
from app.ui.layout.sidebar import SidebarNavigation
from app.ui.pages.catalog_page import CatalogPage
from app.ui.pages.dashboard_page import DashboardPage
from app.ui.widgets.log_panel import LogPanel
from app.ui.widgets.progress_panel import ProgressPanel
from app.ui.widgets.queue_panel import QueuePanel

_MASS_INSTALL_CONFIRM_THRESHOLD = 8


# Janela principal: monta o layout, faz polling ao EventBus e liga os cliques
# da UI as acoes do controller (com pedido de elevacao quando preciso).
class TechToolkitHubApp(ctk.CTk):
    def __init__(self, config: AppConfig, event_bus: EventBus, controller: AppController) -> None:
        ctk.deactivate_automatic_dpi_awareness()

        super().__init__()
        self.app_config = config
        self.event_bus = event_bus
        self.controller = controller
        self._dirty = True
        self._queue_signature: tuple = ()
        self._queue_last_render = 0.0
        self._detail_dialog: ToolDetailDialog | None = None

        ctk.set_appearance_mode(self.app_config.appearance_mode)
        ctk.set_default_color_theme(self.app_config.color_theme)

        self.title(self.app_config.app_name)
        self.minsize(self.app_config.min_width, self.app_config.min_height)
        self.configure(fg_color=COLORS["app_bg"])
        self._apply_startup_geometry()

        self._bind_bus()
        self._build_layout()
        self.after(0, self.controller.bootstrap)
        self.after(self.app_config.event_poll_ms, self._poll_events)

    def _apply_startup_geometry(self) -> None:
        # window_size do config e so o tamanho preferido em ecras grandes; em
        # monitores pequenos (portateis 1366x768, 1280x720, ...) abrir com esse
        # tamanho fixo deixava a janela maior que o proprio ecra. Aqui limitamos
        # ao espaco realmente disponivel e centramos, com margem para a barra
        # de tarefas (winfo_screenheight devolve a altura toda do ecra, nao a
        # area util).
        preferred_width, preferred_height = self._parse_window_size(self.app_config.window_size)
        screen_width = self.winfo_screenwidth()
        screen_height = self.winfo_screenheight()
        taskbar_margin = 70

        usable_width = max(self.app_config.min_width, screen_width - 20)
        usable_height = max(self.app_config.min_height, screen_height - taskbar_margin)

        width = min(preferred_width, usable_width)
        height = min(preferred_height, usable_height)

        x = max(0, (screen_width - width) // 2)
        y = max(0, (screen_height - taskbar_margin - height) // 2)

        self.geometry(f"{width}x{height}+{x}+{y}")

    @staticmethod
    def _parse_window_size(size: str) -> tuple[int, int]:
        width_str, height_str = size.lower().split("x")
        return int(width_str), int(height_str)

    def _bind_bus(self) -> None:
        self.event_bus.subscribe("state.changed", lambda _event: self._mark_dirty())
        self.event_bus.subscribe("log.added", lambda _event: self._mark_dirty())
        self.event_bus.subscribe("detection.completed", lambda _event: self._mark_dirty())

    def _mark_dirty(self) -> None:
        self._dirty = True

    # Grelha principal: sidebar | (header + dashboard/catalogo) | painel direito.
    def _build_layout(self) -> None:
        self.grid_columnconfigure(0, weight=0)
        self.grid_columnconfigure(1, weight=1)
        self.grid_columnconfigure(2, weight=0)
        self.grid_rowconfigure(0, weight=0)
        self.grid_rowconfigure(1, weight=1)

        self.sidebar = SidebarNavigation(
            self,
            on_select=self.controller.set_active_view,
        )
        self.sidebar.grid(row=0, column=0, rowspan=2, sticky="nsew", padx=(14, 0), pady=14)

        self.header = HeaderBar(
            self,
            on_search=self.controller.set_search_query,
            on_install_selected=self._confirm_install_selected,
            on_update_selected=self._confirm_update_selected,
            on_uninstall_selected=self._confirm_uninstall_selected,
            on_refresh=self.controller.refresh_detection_async,
        )
        self.header.grid(row=0, column=1, sticky="ew", padx=18, pady=(18, 10))

        center = ctk.CTkFrame(self, fg_color="transparent")
        center.grid(row=1, column=1, sticky="nsew", padx=18, pady=(0, 18))
        center.grid_rowconfigure(0, weight=0)
        center.grid_rowconfigure(1, weight=1)
        center.grid_columnconfigure(0, weight=1)

        self.dashboard = DashboardPage(
            center,
            on_toggle_category=self.controller.toggle_category_selection,
            on_open_category=self.controller.set_active_view,
        )
        self.dashboard.grid(row=0, column=0, sticky="ew", pady=(0, 12))

        self.catalog = CatalogPage(
            center,
            on_toggle_favorite=self.controller.toggle_favorite,
            on_toggle_selection=self.controller.toggle_selection,
            on_install=self._install_single,
            on_show_details=self._open_tool_details,
            on_open=self.controller.open_tool,
            on_update=self._update_tool,
            on_uninstall=self._confirm_uninstall,
            is_selected=self.controller.is_selected,
        )
        self.catalog.grid(row=1, column=0, sticky="nsew")

        right_panel = ctk.CTkFrame(
            self,
            fg_color=COLORS["surface"],
            corner_radius=8,
            border_width=1,
            border_color=COLORS["border"],
            width=340,
        )
        right_panel.grid(row=0, column=2, rowspan=2, sticky="nsew", padx=(0, 14), pady=14)
        right_panel.grid_rowconfigure(2, weight=1)
        right_panel.grid_columnconfigure(0, weight=1)

        self.progress_panel = ProgressPanel(right_panel)
        self.progress_panel.grid(row=0, column=0, sticky="ew", padx=12, pady=(12, 8))

        self.queue_panel = QueuePanel(right_panel, on_cancel=self.controller.cancel_task)
        self.queue_panel.grid(row=1, column=0, sticky="ew", padx=12, pady=(0, 8))

        self.log_panel = LogPanel(right_panel)
        self.log_panel.grid(row=2, column=0, sticky="nsew", padx=12, pady=(0, 12))

    # Loop principal (via self.after): processa eventos pendentes e redesenha so se algo mudou.
    def _poll_events(self) -> None:
        self.event_bus.dispatch_pending()

        if self._dirty:
            self._dirty = False
            self.refresh_view()

        self._maybe_refresh_queue_panel()

        self.after(self.app_config.event_poll_ms, self._poll_events)

    # So redesenha a fila se algo mudou de estado ou (havendo tarefa ativa) 1x/seg,
    # para o cronometro/MB avancarem sem redesenhar sem necessidade (evita piscar).
    def _maybe_refresh_queue_panel(self) -> None:
        tasks = self.controller.get_queue_tasks()
        signature = tuple((task.task_id, task.state.value) for task in tasks)
        has_active = any(task.state == InstallState.INSTALLING for task in tasks)
        now = time.monotonic()

        changed = signature != self._queue_signature
        due_for_tick = has_active and (now - self._queue_last_render) >= 1.0
        if not (changed or due_for_tick):
            return

        self.queue_panel.set_tasks(tasks)
        self._queue_signature = signature
        self._queue_last_render = now

    # Abre (ou reaproveita/substitui) o dialogo de detalhe de uma ferramenta.
    def _open_tool_details(self, tool_id: str) -> None:
        tool = self.controller.tools_by_id.get(tool_id)
        if tool is None:
            return

        if self._detail_dialog is not None and self._detail_dialog.winfo_exists():
            if self._detail_dialog.tool_id == tool_id:
                self._detail_dialog.lift()
                self._detail_dialog.focus_force()
                return
            self._detail_dialog.destroy()

        self._detail_dialog = ToolDetailDialog(
            self,
            tool=tool,
            on_toggle_favorite=self.controller.toggle_favorite,
            on_install=self._install_single,
            on_open=self.controller.open_tool,
            on_update=self._update_tool,
            on_uninstall=self._confirm_uninstall,
            get_active_task=self.controller.get_active_task_for_tool,
        )

    def _maybe_refresh_detail_dialog(self) -> None:
        if self._detail_dialog is None:
            return
        if not self._detail_dialog.winfo_exists():
            self._detail_dialog = None
            return
        self._detail_dialog.refresh(self.controller.tools_by_id.get(self._detail_dialog.tool_id))

    def _install_single(self, tool_id: str) -> None:
        self._run_elevated(lambda: self.controller.install_single(tool_id))

    def _update_tool(self, tool_id: str) -> None:
        self._run_elevated(lambda: self.controller.update_tool(tool_id))

    def _confirm_uninstall(self, tool_id: str) -> None:
        tool = self.controller.tools_by_id.get(tool_id)
        if tool is None:
            return
        confirmed = ConfirmDialog.ask(
            self,
            title="Desinstalar ferramenta",
            message=f"Vais desinstalar '{tool.name}' do sistema atraves do winget. Esta acao nao pode ser desfeita.",
            confirm_text="Desinstalar",
            danger=True,
        )
        if confirmed:
            self._run_elevated(lambda: self.controller.uninstall_tool(tool_id))

    def _confirm_install_selected(self) -> None:
        count = len(self.controller.selected_tool_ids)
        if count > _MASS_INSTALL_CONFIRM_THRESHOLD:
            confirmed = ConfirmDialog.ask(
                self,
                title="Instalar em lote",
                message=(
                    f"Vais adicionar {count} ferramentas a fila de instalacao de uma vez. "
                    "Isto pode demorar bastante tempo. Continuar?"
                ),
                confirm_text=f"Instalar {count}",
                danger=False,
            )
            if not confirmed:
                return
        self._run_elevated(self.controller.install_selected)

    def _confirm_update_selected(self) -> None:
        count = len(self.controller.selected_tool_ids)
        if count > _MASS_INSTALL_CONFIRM_THRESHOLD:
            confirmed = ConfirmDialog.ask(
                self,
                title="Atualizar em lote",
                message=(
                    f"Vais adicionar {count} ferramentas a fila de atualizacao de uma vez. "
                    "Isto pode demorar bastante tempo. Continuar?"
                ),
                confirm_text=f"Atualizar {count}",
                danger=False,
            )
            if not confirmed:
                return
        self._run_elevated(self.controller.update_selected)

    def _confirm_uninstall_selected(self) -> None:
        count = len(self.controller.selected_tool_ids)
        if count == 0:
            return
        confirmed = ConfirmDialog.ask(
            self,
            title="Desinstalar em lote",
            message=(
                f"Vais desinstalar {count} ferramenta(s) selecionada(s) do sistema atraves do winget. "
                "Esta acao nao pode ser desfeita."
            ),
            confirm_text=f"Desinstalar {count}",
            danger=True,
        )
        if confirmed:
            self._run_elevated(self.controller.uninstall_selected)

    # So corre acoes de instalar/atualizar/remover com admin; senao pede para reiniciar elevado.
    def _run_elevated(self, action) -> None:
        if is_admin():
            action()
            return

        confirmed = ConfirmDialog.ask(
            self,
            title="Privilegios necessarios",
            message=(
                "Instalar, atualizar ou remover ferramentas precisa de privilegios de "
                "administrador.\n\nA aplicacao vai fechar e reabrir elevada; depois "
                "disso, repete a acao."
            ),
            confirm_text="Reiniciar como Administrador",
            danger=False,
        )
        if not confirmed:
            return

        warn_if_insecure_location(paths.PROJECT_ROOT)
        if not relaunch_as_admin():
            ConfirmDialog.ask(
                self,
                title="Elevacao recusada",
                message="O pedido de administrador nao foi aceite. A aplicacao continua sem privilegios elevados.",
                confirm_text="Ok",
                danger=False,
            )
            return

        self.destroy()

    # Redesenha tudo a partir do estado atual do controller (chamado quando self._dirty).
    def refresh_view(self) -> None:
        navigation_items = self.controller.get_navigation_items()
        self.sidebar.render_items(
            navigation_items,
            self.controller.active_view,
            self.controller.get_category_stats(),
        )

        is_dashboard = self.controller.active_view == "Dashboard"
        visible_tools = [] if is_dashboard else self.controller.get_visible_tools()
        self.header.set_context(
            active_view=self.controller.active_view,
            result_count=len(visible_tools),
            selected_count=len(self.controller.selected_tool_ids),
            detection_running=self.controller.detection_in_progress,
            status_filter=self.controller.status_filter,
            on_status_filter=self.controller.set_status_filter,
        )

        if is_dashboard:
            self.dashboard.set_stats(self.controller.get_dashboard_stats())
            self.dashboard.set_categories(self.controller.get_category_stats())
            self.dashboard.grid(row=0, column=0, sticky="ew", pady=(0, 12))
            self.catalog.grid_remove()
        else:
            self.dashboard.grid_remove()
            self.catalog.grid(row=1, column=0, sticky="nsew")
            self.catalog.render_tools(visible_tools)

        self._maybe_refresh_detail_dialog()
        self.progress_panel.set_summary(self.controller.get_installation_summary())
        self.log_panel.set_logs(self.controller.get_logs())
