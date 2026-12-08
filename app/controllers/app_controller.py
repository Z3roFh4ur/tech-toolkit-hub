import time
from threading import Thread

from app.core.config import AppConfig
from app.core.events import Event, EventBus
from app.core.formatting import format_bytes, format_speed
from app.models.enums import InstallAction, InstallState
from app.models.task import InstallationTask
from app.models.tool import ToolDefinition
from app.services.catalog_service import CatalogService
from app.services.detection_service import DetectionService
from app.services.favorites_service import FavoritesService
from app.services.installation_service import InstallationService
from app.services.log_service import LogService
from app.services.search_service import SearchService

_ACTION_LABELS = {
    InstallAction.INSTALL: "Instalacao",
    InstallAction.UPDATE: "Atualizacao",
    InstallAction.UNINSTALL: "Desinstalacao",
}


# Camada entre a UI e os services: guarda o estado da sessao (filtros, selecao,
# ferramentas) e reage aos eventos de instalacao publicando "state.changed"
# para a UI redesenhar.
class AppController:
    def __init__(
        self,
        event_bus: EventBus,
        config: AppConfig,
        catalog_service: CatalogService,
        search_service: SearchService,
        favorites_service: FavoritesService,
        detection_service: DetectionService,
        installation_service: InstallationService,
        log_service: LogService,
    ) -> None:
        self.event_bus = event_bus
        self.config = config
        self.catalog_service = catalog_service
        self.search_service = search_service
        self.favorites_service = favorites_service
        self.detection_service = detection_service
        self.installation_service = installation_service
        self.log_service = log_service

        self.tools: list[ToolDefinition] = []
        self.tools_by_id: dict[str, ToolDefinition] = {}
        self.categories: list[str] = []
        self.active_view = "Dashboard"
        self.search_query = ""
        self.status_filter = "Todos"
        self.selected_tool_ids: set[str] = set()
        self.detail_tool_id: str | None = None
        self.detection_in_progress = False
        self._bind_events()

    # Chamado uma vez no arranque: carrega o catalogo e lanca a primeira deteccao.
    def bootstrap(self) -> None:
        self.tools = self.catalog_service.load_catalog()
        self.tools_by_id = {tool.tool_id: tool for tool in self.tools}
        self.categories = self.catalog_service.get_categories(self.tools)
        self.log_service.info(f"Catalogo carregado com {len(self.tools)} ferramentas.")
        self.event_bus.publish("state.changed")
        self.refresh_detection_async()

    # Liga-se aos eventos que o InstallationService publica durante uma instalacao.
    def _bind_events(self) -> None:
        self.event_bus.subscribe("installation.queued", self._on_installation_queued)
        self.event_bus.subscribe("installation.started", self._on_installation_started)
        self.event_bus.subscribe("installation.output", self._on_installation_output)
        self.event_bus.subscribe("installation.finished", self._on_installation_finished)

    def get_navigation_items(self) -> list[str]:
        return ["Dashboard", "Favoritos", *self.categories]

    def set_active_view(self, view_name: str) -> None:
        self.active_view = view_name
        self.event_bus.publish("state.changed")

    def set_search_query(self, query: str) -> None:
        self.search_query = query
        self.event_bus.publish("state.changed")

    def set_status_filter(self, status_filter: str) -> None:
        self.status_filter = status_filter
        self.event_bus.publish("state.changed")

    def get_visible_tools(self) -> list[ToolDefinition]:
        return self.search_service.filter_tools(
            tools=self.tools,
            active_view=self.active_view,
            query=self.search_query,
            status_filter=self.status_filter,
        )

    # Numeros dos 4 cartoes do topo do Dashboard.
    def get_dashboard_stats(self) -> list[dict[str, str]]:
        total = len(self.tools)
        installed = sum(1 for tool in self.tools if tool.installed)
        favorites = sum(1 for tool in self.tools if tool.favorite)
        selected = len(self.selected_tool_ids)
        updates = sum(1 for tool in self.tools if tool.status == InstallState.UPDATE_AVAILABLE)
        return [
            {"title": "Catalogo", "value": str(total), "caption": "pacotes prontos"},
            {"title": "Instaladas", "value": str(installed), "caption": "detectadas no Windows"},
            {"title": "Atualizacoes", "value": str(updates), "caption": "pendentes"},
            {"title": "Selecionadas", "value": str(selected), "caption": f"{favorites} favoritas"},
        ]

    # Numeros por categoria mostrados nos cartoes do Dashboard.
    def get_category_stats(self) -> list[dict[str, str | int | bool]]:
        stats = []
        for category in self.categories:
            ids = [tool.tool_id for tool in self.tools if tool.category == category]
            total = len(ids)
            installed = sum(1 for tool in self.tools if tool.category == category and tool.installed)
            selected = sum(1 for tool_id in ids if tool_id in self.selected_tool_ids)
            stats.append(
                {
                    "name": category,
                    "total": total,
                    "installed": installed,
                    "selected": selected,
                    "all_selected": total > 0 and selected == total,
                }
            )
        return stats

    # Botao "Selecionar tudo" de uma categoria: liga se faltar alguma, desliga se ja esta tudo selecionado.
    def toggle_category_selection(self, category: str) -> None:
        ids = [tool.tool_id for tool in self.tools if tool.category == category]
        if ids and all(tool_id in self.selected_tool_ids for tool_id in ids):
            self.selected_tool_ids.difference_update(ids)
        else:
            self.selected_tool_ids.update(ids)
        self.event_bus.publish("state.changed")

    # Ferramenta a mostrar no dialogo de detalhe (ou a primeira visivel, se nenhuma escolhida).
    def get_selected_detail_tool(self) -> ToolDefinition | None:
        if self.detail_tool_id and self.detail_tool_id in self.tools_by_id:
            return self.tools_by_id[self.detail_tool_id]
        visible = self.get_visible_tools()
        return visible[0] if visible else None

    def select_detail_tool(self, tool_id: str) -> None:
        self.detail_tool_id = tool_id
        self.event_bus.publish("state.changed")

    def toggle_favorite(self, tool_id: str) -> None:
        tool = self.tools_by_id[tool_id]
        tool.favorite = self.favorites_service.toggle(tool_id, tool.favorite)
        self.log_service.info(
            f"{tool.name} {'adicionada aos favoritos' if tool.favorite else 'removida dos favoritos'}."
        )
        self.event_bus.publish("state.changed")

    def toggle_selection(self, tool_id: str) -> None:
        if tool_id in self.selected_tool_ids:
            self.selected_tool_ids.remove(tool_id)
        else:
            self.selected_tool_ids.add(tool_id)
        self.event_bus.publish("state.changed")

    # install/update/uninstall_selected: acao em lote sobre a checkbox-selecao atual.
    def install_selected(self) -> None:
        selected = [self.tools_by_id[tool_id] for tool_id in self.selected_tool_ids if tool_id in self.tools_by_id]
        if not selected:
            self.log_service.warning("Nenhuma ferramenta selecionada para instalacao.")
            return

        installable = [tool for tool in selected if tool.status not in {InstallState.INSTALLING, InstallState.QUEUED}]
        if not installable:
            self.log_service.warning("As ferramentas selecionadas ja estao em processamento.")
            return

        self.installation_service.install_many(installable)

    def update_selected(self) -> None:
        selected = [self.tools_by_id[tool_id] for tool_id in self.selected_tool_ids if tool_id in self.tools_by_id]
        if not selected:
            self.log_service.warning("Nenhuma ferramenta selecionada para atualizar.")
            return

        updatable = [
            tool
            for tool in selected
            if tool.installed and tool.status not in {InstallState.INSTALLING, InstallState.QUEUED}
        ]
        if not updatable:
            self.log_service.warning("Nenhuma das ferramentas selecionadas esta instalada e livre para atualizar.")
            return

        self.installation_service.update_many(updatable)

    def uninstall_selected(self) -> None:
        selected = [self.tools_by_id[tool_id] for tool_id in self.selected_tool_ids if tool_id in self.tools_by_id]
        if not selected:
            self.log_service.warning("Nenhuma ferramenta selecionada para desinstalar.")
            return

        uninstallable = [
            tool
            for tool in selected
            if tool.installed and tool.status not in {InstallState.INSTALLING, InstallState.QUEUED}
        ]
        if not uninstallable:
            self.log_service.warning("Nenhuma das ferramentas selecionadas esta instalada e livre para desinstalar.")
            return

        self.installation_service.uninstall_many(uninstallable)

    # Variante de 1 ferramenta so, usada pelos botoes de cada cartao/dialogo.
    def install_single(self, tool_id: str) -> None:
        tool = self.tools_by_id[tool_id]
        if tool.status in {InstallState.INSTALLING, InstallState.QUEUED}:
            self.log_service.warning(f"{tool.name} ja esta em processamento.")
            return
        self.installation_service.install_tool(tool)

    def open_tool(self, tool_id: str) -> None:
        tool = self.tools_by_id[tool_id]
        if not tool.installed and tool.status not in {InstallState.INSTALLED, InstallState.SUCCESS}:
            self.log_service.warning(f"{tool.name} ainda nao parece estar instalada.")
            return
        self.installation_service.open_tool(tool)

    def update_tool(self, tool_id: str) -> None:
        tool = self.tools_by_id[tool_id]
        if tool.status in {InstallState.INSTALLING, InstallState.QUEUED}:
            self.log_service.warning(f"{tool.name} ja esta em processamento.")
            return
        self.installation_service.update_tool(tool)

    def uninstall_tool(self, tool_id: str) -> None:
        tool = self.tools_by_id[tool_id]
        if tool.status in {InstallState.INSTALLING, InstallState.QUEUED}:
            self.log_service.warning(f"{tool.name} ja esta em processamento.")
            return
        self.installation_service.uninstall_tool(tool)

    def cancel_task(self, task_id: str) -> None:
        self.installation_service.cancel_task(task_id)

    def get_queue_tasks(self) -> list[InstallationTask]:
        return self.installation_service.get_queue_snapshot()

    # Task em curso/fila desta ferramenta, se houver - usado para mostrar MB/velocidade ao vivo.
    def get_active_task_for_tool(self, tool_id: str) -> InstallationTask | None:
        for task in self.installation_service.get_queue_snapshot():
            if task.tool_id == tool_id and task.state in {InstallState.QUEUED, InstallState.INSTALLING}:
                return task
        return None

    # Lanca a deteccao numa thread de fundo (winget list/upgrade demoram; nao pode bloquear a UI).
    def refresh_detection_async(self) -> None:
        if self.detection_in_progress:
            return

        self.detection_in_progress = True
        self.log_service.info("A verificar ferramentas instaladas...")
        self.event_bus.publish("state.changed")
        Thread(target=self._run_detection, daemon=True).start()

    def _run_detection(self) -> None:
        available, message = self.detection_service.refresh_installation_state(self.tools)
        self.detection_in_progress = False
        if message:
            self.log_service.warning(message)
        self.event_bus.publish("detection.completed", winget_available=available)
        self.event_bus.publish("state.changed")

    def get_installation_summary(self) -> dict[str, float | int | str]:
        # Usa a fila real de tasks (limitada aos ultimos concluidos) em vez do
        # estado acumulado de self.tools - senao instalacoes antigas ja concluidas
        # ficavam contadas para sempre e o rácio "X/Y concluidas" nao refletia a
        # fila atual (parecia "ja quase pronta" mal se adicionava algo novo).
        tasks = self.installation_service.get_queue_snapshot()
        total = len(tasks)
        active = sum(1 for task in tasks if task.state == InstallState.INSTALLING)
        queued = sum(1 for task in tasks if task.state == InstallState.QUEUED)
        finished = sum(1 for task in tasks if task.state in {InstallState.SUCCESS, InstallState.FAILED})
        ratio = (finished / total) if total else 0.0
        headline = "Sem instalacoes ativas" if total == 0 else f"{finished}/{total} concluidas"

        installing_tasks = [task for task in tasks if task.state == InstallState.INSTALLING]
        remaining_bytes = sum(
            max(0.0, task.total_bytes - (task.downloaded_bytes or 0.0))
            for task in installing_tasks
            if task.total_bytes
        )
        total_speed = sum(task.speed_bps for task in installing_tasks if task.speed_bps)
        detail_parts = []
        if remaining_bytes:
            detail_parts.append(f"faltam {format_bytes(remaining_bytes)}")
        speed_text = format_speed(total_speed)
        if speed_text:
            detail_parts.append(speed_text)

        return {
            "total": total,
            "active": active,
            "queued": queued,
            "finished": finished,
            "ratio": ratio,
            "headline": headline,
            "detail": " · ".join(detail_parts),
        }

    def get_logs(self):
        return self.log_service.entries

    def is_selected(self, tool_id: str) -> bool:
        return tool_id in self.selected_tool_ids

    # Handlers de "installation.*" (ligados em _bind_events): mantem tool.status/
    # progress/last_message sincronizados com a task correspondente na fila.
    def _on_installation_queued(self, event: Event) -> None:
        task = event.payload["task"]
        tool = self.tools_by_id.get(task.tool_id)
        if tool is None:
            return
        tool.status = InstallState.QUEUED
        tool.progress = 0.08
        tool.last_message = f"Na fila ({_ACTION_LABELS[task.action]})."
        task.progress = tool.progress
        tool.last_action_at = time.monotonic()
        self.event_bus.publish("state.changed")

    def _on_installation_started(self, event: Event) -> None:
        task = event.payload["task"]
        tool = self.tools_by_id.get(task.tool_id)
        if tool is None:
            return
        tool.status = InstallState.INSTALLING
        tool.progress = 0.35
        tool.last_message = f"{_ACTION_LABELS[task.action]} em curso."
        task.progress = tool.progress
        tool.last_action_at = time.monotonic()
        self.event_bus.publish("state.changed")

    def _on_installation_output(self, event: Event) -> None:
        task = event.payload["task"]
        line = event.payload["line"]
        tool = self.tools_by_id.get(task.tool_id)
        if tool is None:
            return
        tool.last_message = line
        # task.progress ja reflete o parsing real (%/MB) feito pelo InstallationService;
        # o tool so segue esse valor para o cartao do catalogo mostrar o mesmo numero.
        tool.progress = task.progress
        tool.last_action_at = time.monotonic()
        self.log_service.info(f"[{tool.name}] {line}")
        self.event_bus.publish("state.changed")

    def _on_installation_finished(self, event: Event) -> None:
        task = event.payload["task"]
        success = event.payload["success"]
        message = event.payload["message"]
        tool = self.tools_by_id.get(task.tool_id)
        if tool is None:
            return

        if task.action == InstallAction.UNINSTALL:
            tool.installed = False if success else tool.installed
            tool.status = InstallState.AVAILABLE if success else InstallState.FAILED
            tool.progress = 0.0 if success else tool.progress
        else:
            tool.installed = True if success else tool.installed
            tool.status = InstallState.SUCCESS if success else InstallState.FAILED
            tool.progress = 1.0 if success else 0.0

        tool.last_message = message
        task.progress = tool.progress
        tool.last_action_at = time.monotonic()
        self.selected_tool_ids.discard(tool.tool_id)
        self.event_bus.publish("state.changed")
