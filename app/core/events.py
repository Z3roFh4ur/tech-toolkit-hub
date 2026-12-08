from collections import defaultdict
from dataclasses import dataclass, field
from queue import Empty, Queue
from threading import Lock
from typing import Any, Callable


@dataclass(slots=True)
class Event:
    name: str
    payload: dict[str, Any] = field(default_factory=dict)


EventHandler = Callable[[Event], None]


# Publish pode ser chamado de qualquer thread (ex: workers de instalacao);
# dispatch_pending so deve correr na thread principal do Tkinter, para os
# handlers poderem mexer em widgets sem violar o threading do Tk.
class EventBus:
    def __init__(self) -> None:
        self._subscribers: dict[str, list[EventHandler]] = defaultdict(list)
        self._queue: Queue[Event] = Queue()
        self._lock = Lock()

    def subscribe(self, event_name: str, handler: EventHandler) -> None:
        with self._lock:
            self._subscribers[event_name].append(handler)

    def publish(self, event_name: str, **payload: Any) -> None:
        self._queue.put(Event(name=event_name, payload=payload))

    # Chamado a cada tick do loop principal (app.py:_poll_events).
    def dispatch_pending(self, limit: int = 200) -> int:
        processed = 0
        while processed < limit:
            try:
                event = self._queue.get_nowait()
            except Empty:
                break

            handlers = []
            with self._lock:
                handlers.extend(self._subscribers.get(event.name, []))
                handlers.extend(self._subscribers.get("*", []))

            for handler in handlers:
                handler(event)

            processed += 1

        return processed
