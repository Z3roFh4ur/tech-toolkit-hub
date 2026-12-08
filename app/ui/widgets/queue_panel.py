import time

import customtkinter as ctk

from app.core.formatting import describe_download_detail
from app.core.theme import COLORS, STATUS_COLORS
from app.models.enums import InstallAction, InstallState
from app.models.task import InstallationTask
from app.ui.icon_cache import get_icon

_ACTION_LABELS = {
    InstallAction.INSTALL: "Instalar",
    InstallAction.UPDATE: "Atualizar",
    InstallAction.UNINSTALL: "Desinstalar",
}

_STATE_LABELS = {
    InstallState.QUEUED: "Em fila",
    InstallState.INSTALLING: "Em curso",
    InstallState.SUCCESS: "Concluido",
    InstallState.FAILED: "Erro",
}


class _QueueRow(ctk.CTkFrame):
    """Uma linha da fila. Os widgets sao criados uma unica vez e so atualizados
    em `refresh`, para a lista nao piscar sempre que chega um evento novo."""

    def __init__(self, master, task: InstallationTask, on_cancel) -> None:
        super().__init__(
            master,
            fg_color=COLORS["surface_alt"],
            corner_radius=6,
            border_width=1,
            border_color=COLORS["border"],
        )
        self.on_cancel = on_cancel
        self.task_id = task.task_id
        self.grid_columnconfigure(1, weight=1)

        icon_image = get_icon(task.tool_id, size=26)
        self.icon_label = ctk.CTkLabel(
            self,
            text="" if icon_image else "APP",
            image=icon_image,
            width=26,
            height=26,
            corner_radius=6,
            fg_color=COLORS["surface_warm"],
            font=ctk.CTkFont(size=8, weight="bold"),
        )
        self.icon_label.grid(row=0, column=0, rowspan=3, sticky="w", padx=(10, 8), pady=8)

        self.title_label = ctk.CTkLabel(
            self,
            text="",
            anchor="w",
            text_color=COLORS["text"],
            font=ctk.CTkFont(size=12, weight="bold"),
        )
        self.title_label.grid(row=0, column=1, sticky="ew", padx=(0, 6), pady=(8, 0))

        self.state_label = ctk.CTkLabel(
            self,
            text="",
            anchor="w",
            font=ctk.CTkFont(size=11),
        )
        self.state_label.grid(row=1, column=1, sticky="ew", padx=(0, 6))

        self.detail_label = ctk.CTkLabel(
            self,
            text="",
            anchor="w",
            text_color=COLORS["muted"],
            font=ctk.CTkFont(size=10),
        )
        self.detail_label.grid(row=2, column=1, sticky="ew", padx=(0, 6), pady=(0, 4))

        self.progress_bar = ctk.CTkProgressBar(
            self,
            height=4,
            fg_color=COLORS["surface_soft"],
        )
        self.progress_bar.grid(row=3, column=0, columnspan=2, sticky="ew", padx=(10, 10), pady=(0, 8))

        self.cancel_button = ctk.CTkButton(
            self,
            text="Cancelar",
            width=76,
            height=26,
            corner_radius=6,
            fg_color=COLORS["surface_soft"],
            hover_color=COLORS["danger"],
            text_color=COLORS["text"],
            command=lambda: self.on_cancel(self.task_id),
        )
        self.cancel_button.grid(row=0, column=2, rowspan=3, padx=(0, 10), pady=8)

        self._last_signature: tuple | None = None
        self.refresh(task)

    def refresh(self, task: InstallationTask) -> None:
        elapsed = None
        if task.state == InstallState.INSTALLING and task.started_at is not None:
            elapsed = int(max(0.0, time.monotonic() - task.started_at))

        signature = (
            task.state,
            round(task.progress, 3),
            task.downloaded_bytes,
            task.total_bytes,
            round(task.speed_bps or 0.0, 1),
            elapsed,
        )
        if signature == self._last_signature:
            return
        self._last_signature = signature

        state_color = STATUS_COLORS.get(task.state.value, COLORS["muted"])
        self.configure(
            border_color=state_color if task.state == InstallState.INSTALLING else COLORS["border"]
        )
        self.icon_label.configure(text_color=state_color)
        self.title_label.configure(text=f"{_ACTION_LABELS[task.action]} - {task.tool_name}")
        self.state_label.configure(text=self._describe_state(task, elapsed), text_color=state_color)
        self.detail_label.configure(text=self._describe_detail(task))
        self.progress_bar.configure(progress_color=state_color)
        self.progress_bar.set(task.progress)

        if task.state == InstallState.QUEUED:
            self.cancel_button.grid()
        else:
            self.cancel_button.grid_remove()

    @staticmethod
    def _describe_state(task: InstallationTask, elapsed: int | None) -> str:
        label = _STATE_LABELS.get(task.state, task.state.value)
        if task.state == InstallState.INSTALLING and elapsed is not None:
            return f"{label} - {elapsed}s"
        return label

    @staticmethod
    def _describe_detail(task: InstallationTask) -> str:
        if task.state != InstallState.INSTALLING:
            return ""
        return describe_download_detail(task.downloaded_bytes, task.total_bytes, task.speed_bps)


# Lista de tarefas de instalacao no painel direito (fila + em curso + recentes).
class QueuePanel(ctk.CTkFrame):
    def __init__(self, master, on_cancel) -> None:
        super().__init__(
            master,
            fg_color=COLORS["surface"],
            corner_radius=8,
            border_width=1,
            border_color=COLORS["border"],
        )
        self.on_cancel = on_cancel
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        self.title_label = ctk.CTkLabel(
            self,
            text="Fila de instalacao",
            font=ctk.CTkFont(size=15, weight="bold"),
            text_color=COLORS["text"],
            anchor="w",
        )
        self.title_label.grid(row=0, column=0, sticky="ew", padx=14, pady=(12, 6))

        self.list_frame = ctk.CTkScrollableFrame(self, fg_color="transparent", height=190)
        self.list_frame.grid(row=1, column=0, sticky="nsew", padx=8, pady=(0, 12))
        self.list_frame.grid_columnconfigure(0, weight=1)

        self._rows: dict[str, _QueueRow] = {}
        self._empty_label: ctk.CTkLabel | None = None
        self._last_order: tuple[str, ...] = ()

    def set_tasks(self, tasks: list[InstallationTask]) -> None:
        active = sum(1 for task in tasks if task.state == InstallState.INSTALLING)
        queued = sum(1 for task in tasks if task.state == InstallState.QUEUED)
        self.title_label.configure(text=f"Fila de instalacao ({active} ativa, {queued} em espera)")

        visible_ids = {task.task_id for task in tasks}
        for task_id in list(self._rows):
            if task_id not in visible_ids:
                self._rows.pop(task_id).destroy()
                self._last_order = ()

        if not tasks:
            if self._empty_label is None:
                self._empty_label = ctk.CTkLabel(
                    self.list_frame,
                    text="Sem tarefas na fila.",
                    text_color=COLORS["muted"],
                    font=ctk.CTkFont(size=12),
                )
                self._empty_label.grid(row=0, column=0, sticky="w", padx=8, pady=8)
            return

        if self._empty_label is not None:
            self._empty_label.destroy()
            self._empty_label = None

        order = tuple(task.task_id for task in tasks)
        reposition = order != self._last_order
        self._last_order = order

        for index, task in enumerate(tasks):
            row = self._rows.get(task.task_id)
            if row is None:
                row = _QueueRow(self.list_frame, task, self.on_cancel)
                self._rows[task.task_id] = row
                reposition = True
            else:
                row.refresh(task)
            if reposition:
                row.grid(row=index, column=0, sticky="ew", pady=3, padx=2)
