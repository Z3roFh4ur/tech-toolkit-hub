import os
import re
import subprocess
import threading
import time
import webbrowser
from collections import deque
from uuid import uuid4

from app.core.events import EventBus
from app.models.enums import InstallAction, InstallState
from app.models.task import InstallationTask
from app.models.tool import InstallMethod, ToolDefinition
from app.services.installers.registry import InstallerRegistry
from app.services.log_service import LogService
from app.services.system.launcher import resolve_launch_target

_ACTION_LABELS = {
    InstallAction.INSTALL: "Instalacao",
    InstallAction.UPDATE: "Atualizacao",
    InstallAction.UNINSTALL: "Desinstalacao",
}

_OUTPUT_THROTTLE_SECONDS = 0.25

# Codigo de saida do winget para "upgrade pedido mas nao ha versao mais recente".
_WINGET_NO_APPLICABLE_UPDATE = 0x8A15002B

_UNIT_MULTIPLIERS = {"B": 1, "KB": 1024, "MB": 1024**2, "GB": 1024**3}
_SIZE_PATTERN = re.compile(
    r"([\d]+(?:[.,]\d+)?)\s*(KB|MB|GB|B)\s*/\s*([\d]+(?:[.,]\d+)?)\s*(KB|MB|GB|B)",
    re.IGNORECASE,
)
_PERCENT_PATTERN = re.compile(r"(\d{1,3})\s*%")

# Fracao da barra reservada ao download/instalacao real; o resto (inicio/fim)
# fica para os saltos "em fila" / "concluido" feitos pelo controller.
_PROGRESS_FLOOR = 0.05
_PROGRESS_CEILING = 0.95
_SPEED_EMA_ALPHA = 0.3


def _parse_progress_line(line: str) -> tuple[float | None, float | None, float | None]:
    """Extrai (percentagem 0-1, bytes transferidos, bytes totais) de uma linha de output."""
    size_match = _SIZE_PATTERN.search(line)
    if size_match:
        done_raw, done_unit, total_raw, total_unit = size_match.groups()
        done_bytes = float(done_raw.replace(",", ".")) * _UNIT_MULTIPLIERS[done_unit.upper()]
        total_bytes = float(total_raw.replace(",", ".")) * _UNIT_MULTIPLIERS[total_unit.upper()]
        percent = (done_bytes / total_bytes) if total_bytes > 0 else None
        return percent, done_bytes, total_bytes

    percent_match = _PERCENT_PATTERN.search(line)
    if percent_match:
        value = min(100, max(0, int(percent_match.group(1))))
        return value / 100, None, None

    return None, None, None


# Fila de instalacao: 1+ workers em threads de fundo correm winget/etc um de
# cada vez (ou em paralelo, consoante max_workers) e publicam eventos no EventBus.
class InstallationService:
    def __init__(
        self,
        event_bus: EventBus,
        log_service: LogService,
        installer_registry: InstallerRegistry,
        max_workers: int = 1,
    ) -> None:
        self.event_bus = event_bus
        self.log_service = log_service
        self.installer_registry = installer_registry

        self._lock = threading.Lock()
        self._not_empty = threading.Condition(self._lock)
        self._pending: list[tuple[InstallationTask, ToolDefinition, InstallMethod, object]] = []
        self._active_tasks: dict[str, InstallationTask] = {}
        self._recent_finished: deque[InstallationTask] = deque(maxlen=8)

        worker_count = max(1, max_workers)
        self._workers = [threading.Thread(target=self._worker_loop, daemon=True) for _ in range(worker_count)]
        for worker in self._workers:
            worker.start()

    def install_many(self, tools: list[ToolDefinition]) -> list[InstallationTask]:
        return self._enqueue_many(tools, InstallAction.INSTALL)

    def update_many(self, tools: list[ToolDefinition]) -> list[InstallationTask]:
        return self._enqueue_many(tools, InstallAction.UPDATE)

    def uninstall_many(self, tools: list[ToolDefinition]) -> list[InstallationTask]:
        return self._enqueue_many(tools, InstallAction.UNINSTALL)

    def install_tool(self, tool: ToolDefinition) -> InstallationTask | None:
        return self._enqueue(tool, InstallAction.INSTALL)

    def update_tool(self, tool: ToolDefinition) -> InstallationTask | None:
        return self._enqueue(tool, InstallAction.UPDATE)

    def uninstall_tool(self, tool: ToolDefinition) -> InstallationTask | None:
        return self._enqueue(tool, InstallAction.UNINSTALL)

    def _enqueue_many(self, tools: list[ToolDefinition], action: InstallAction) -> list[InstallationTask]:
        tasks: list[InstallationTask] = []
        for tool in tools:
            task = self._enqueue(tool, action)
            if task is not None:
                tasks.append(task)
        return tasks

    # "Abrir": tenta o executavel/atalho detetado; sem isso, abre a homepage no browser.
    def open_tool(self, tool: ToolDefinition) -> None:
        target = resolve_launch_target(tool)
        if target is not None:
            try:
                os.startfile(target)  # type: ignore[attr-defined]
                self.log_service.info(f"A abrir {tool.name} ({target}).")
                return
            except OSError as error:
                self.log_service.warning(f"Nao foi possivel abrir {target}: {error}")

        if tool.homepage:
            webbrowser.open(tool.homepage)
            self.log_service.info(
                f"Executavel de {tool.name} nao encontrado localmente; a abrir a homepage."
            )
        else:
            self.log_service.warning(f"Nao foi possivel localizar {tool.name} nem uma homepage associada.")

    # So cancela tarefas ainda em fila; uma instalacao ja a correr nao pode ser interrompida.
    def cancel_task(self, task_id: str) -> bool:
        with self._lock:
            for index, (task, *_rest) in enumerate(self._pending):
                if task.task_id == task_id:
                    del self._pending[index]
                    task.finished_at = time.monotonic()
                    task.state = InstallState.FAILED
                    self._recent_finished.append(task)
                    self.event_bus.publish(
                        "installation.finished",
                        task=task,
                        success=False,
                        return_code=None,
                        message="Cancelado antes de iniciar.",
                        cancelled=True,
                    )
                    return True
        return False

    # Estado atual da fila para a UI: ativas + pendentes + ultimas concluidas.
    def get_queue_snapshot(self) -> list[InstallationTask]:
        with self._lock:
            snapshot = list(self._active_tasks.values())
            snapshot.extend(task for task, *_ in self._pending)
            snapshot.extend(reversed(self._recent_finished))
        return snapshot

    # Cria a task e poe-na na fila; None se a ferramenta nao tiver provider valido.
    def _enqueue(self, tool: ToolDefinition, action: InstallAction) -> InstallationTask | None:
        method = tool.primary_method
        if method is None:
            self.log_service.warning(f"Sem metodo configurado para {tool.name}.")
            self.event_bus.publish("installation.skipped", tool_id=tool.tool_id)
            return None

        provider = self.installer_registry.get_provider(method.type)
        if provider is None:
            self.log_service.warning(
                f"Metodo {method.type.value} ainda nao esta implementado para {tool.name}."
            )
            self.event_bus.publish("installation.skipped", tool_id=tool.tool_id)
            return None

        task = InstallationTask(
            task_id=str(uuid4()),
            tool_id=tool.tool_id,
            tool_name=tool.name,
            action=action,
            state=InstallState.QUEUED,
            progress=0.05,
        )
        with self._not_empty:
            self._pending.append((task, tool, method, provider))
            self._not_empty.notify()
        self.event_bus.publish("installation.queued", task=task)
        return task

    # Corre para sempre numa thread de fundo: espera por trabalho e processa-o um a um.
    def _worker_loop(self) -> None:
        while True:
            with self._not_empty:
                while not self._pending:
                    self._not_empty.wait()
                task, tool, method, provider = self._pending.pop(0)
                self._active_tasks[task.task_id] = task

            self._run_task(task, tool, method, provider)

            with self._lock:
                self._active_tasks.pop(task.task_id, None)
                self._recent_finished.append(task)

    def _run_task(
        self,
        task: InstallationTask,
        tool: ToolDefinition,
        method: InstallMethod,
        provider,
    ) -> None:
        # Corre o comando de instalacao a serio e le o output linha a linha ate acabar.
        task.started_at = time.monotonic()
        task.state = InstallState.INSTALLING
        self.event_bus.publish("installation.started", task=task)
        label = _ACTION_LABELS[task.action]

        try:
            command = provider.build_command(tool, method, task.action)
        except ValueError as error:
            self.log_service.error(str(error))
            task.finished_at = time.monotonic()
            task.state = InstallState.FAILED
            self.event_bus.publish(
                "installation.finished", task=task, success=False, return_code=-1, message=str(error)
            )
            return

        self.log_service.info(f"{label} de {tool.name}: {' '.join(command)}")

        try:
            process = subprocess.Popen(
                command,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                encoding="utf-8",
                errors="ignore",
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
        except (FileNotFoundError, OSError) as error:
            self.log_service.error(f"Falha ao iniciar {tool.name}: {error}")
            task.finished_at = time.monotonic()
            task.state = InstallState.FAILED
            self.event_bus.publish(
                "installation.finished", task=task, success=False, return_code=-1, message=str(error)
            )
            return

        if process.stdout is not None:
            last_emit = 0.0
            pending_line: str | None = None
            last_sample_time: float | None = None
            last_sample_bytes: float | None = None
            seen_real_progress = False

            for line in process.stdout:
                cleaned = line.strip()
                if not cleaned:
                    continue
                now = time.monotonic()

                # A progressao real (percentagem/bytes) e sempre atualizada, mesmo em
                # linhas que o throttle abaixo vai descartar do log - senao a
                # velocidade calculada fica errada por causa dos saltos de tempo.
                percent, downloaded, total = _parse_progress_line(cleaned)
                if percent is not None:
                    seen_real_progress = True
                    task.progress = _PROGRESS_FLOOR + percent * (_PROGRESS_CEILING - _PROGRESS_FLOOR)
                    if downloaded is not None:
                        task.downloaded_bytes = downloaded
                        task.total_bytes = total
                        if last_sample_time is not None:
                            dt = now - last_sample_time
                            db = downloaded - (last_sample_bytes or 0.0)
                            if dt > 0.05 and db >= 0:
                                instant_speed = db / dt
                                task.speed_bps = (
                                    instant_speed
                                    if task.speed_bps is None
                                    else _SPEED_EMA_ALPHA * instant_speed
                                    + (1 - _SPEED_EMA_ALPHA) * task.speed_bps
                                )
                        last_sample_time = now
                        last_sample_bytes = downloaded
                elif not seen_real_progress:
                    task.progress = min(0.45, max(task.progress + 0.02, _PROGRESS_FLOOR))

                if now - last_emit < _OUTPUT_THROTTLE_SECONDS:
                    pending_line = cleaned
                    continue
                last_emit = now
                pending_line = None
                self.event_bus.publish("installation.output", task=task, line=cleaned)

            if pending_line is not None:
                self.event_bus.publish("installation.output", task=task, line=pending_line)

        process.wait()
        task.finished_at = time.monotonic()
        task.speed_bps = None

        # winget devolve o codigo 0x8A15002B (nao zero) quando pedimos 'upgrade' a uma
        # ferramenta que ja esta na versao mais recente. Nao e uma falha - confirmado ao
        # correr 'winget upgrade' a serio contra uma instalacao ja atualizada - mas sem
        # este caso especial a fila mostrava "Erro" para uma atualizacao que nao tinha nada
        # para fazer.
        no_update_needed = (
            task.action == InstallAction.UPDATE
            and (process.returncode & 0xFFFFFFFF) == _WINGET_NO_APPLICABLE_UPDATE
        )
        success = process.returncode == 0 or no_update_needed
        task.state = InstallState.SUCCESS if success else InstallState.FAILED
        if no_update_needed:
            message = f"{tool.name} ja esta na versao mais recente."
        else:
            message = (
                f"{label} concluida." if success else f"{label} falhou (codigo {process.returncode})."
            )
        if success:
            self.log_service.info(f"{tool.name}: {message}")
        else:
            self.log_service.error(f"{tool.name}: {message}")

        self.event_bus.publish(
            "installation.finished",
            task=task,
            success=success,
            return_code=process.returncode,
            message=message,
        )
