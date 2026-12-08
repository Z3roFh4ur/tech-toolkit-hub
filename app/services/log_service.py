from dataclasses import dataclass
from datetime import datetime

from app.core.events import EventBus


@dataclass(slots=True)
class LogEntry:
    timestamp: str
    level: str
    message: str


class LogService:
    def __init__(self, event_bus: EventBus, max_entries: int = 250) -> None:
        self.event_bus = event_bus
        self.max_entries = max_entries
        self._entries: list[LogEntry] = []

    @property
    def entries(self) -> list[LogEntry]:
        return list(self._entries)

    def info(self, message: str) -> None:
        self._append("INFO", message)

    def warning(self, message: str) -> None:
        self._append("WARN", message)

    def error(self, message: str) -> None:
        self._append("ERROR", message)

    def _append(self, level: str, message: str) -> None:
        entry = LogEntry(
            timestamp=datetime.now().strftime("%H:%M:%S"),
            level=level,
            message=message,
        )
        self._entries.append(entry)
        self._entries = self._entries[-self.max_entries :]  # so guarda os ultimos N
        self.event_bus.publish("log.added", entry=entry)
