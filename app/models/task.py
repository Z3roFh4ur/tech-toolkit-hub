import time
from dataclasses import dataclass, field

from app.models.enums import InstallAction, InstallState


# Uma entrada na fila de instalacao (InstallationService), do "posto na fila"
# ao "concluido"; e um objeto por pedido, nao por ferramenta.
@dataclass(slots=True)
class InstallationTask:
    task_id: str
    tool_id: str
    tool_name: str
    action: InstallAction = InstallAction.INSTALL
    state: InstallState = InstallState.QUEUED
    progress: float = 0.0
    queued_at: float = field(default_factory=time.monotonic)
    started_at: float | None = None
    finished_at: float | None = None
    # Preenchidos so quando o instalador (ex: winget) reporta bytes reais no output.
    downloaded_bytes: float | None = None
    total_bytes: float | None = None
    speed_bps: float | None = None
