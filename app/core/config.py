from dataclasses import dataclass, field
from pathlib import Path

from app.core import paths


# Definicoes gerais da app; window_size e o tamanho preferido, nao o real
# (app.py ajusta ao ecra disponivel no arranque - ver _apply_startup_geometry).
@dataclass(slots=True)
class AppConfig:
    app_name: str = "Tech Toolkit Hub"
    window_size: str = "1520x920"
    min_width: int = 1180
    min_height: int = 660
    appearance_mode: str = "dark"
    color_theme: str = "dark-blue"
    event_poll_ms: int = 120  # frequencia do loop principal (app.py:_poll_events)
    max_parallel_installs: int = 1
    catalog_path: Path = paths.CATALOG_FILE
    favorites_state_path: Path = paths.FAVORITES_FILE
    # Ordem de exibicao das categorias na barra lateral.
    preferred_categories: list[str] = field(
        default_factory=lambda: [
            "Rede",
            "Cyberseguranca",
            "Monitorizacao",
            "Administracao Windows",
            "Desenvolvimento",
            "Virtualizacao",
            "Bases de Dados",
            "Cloud",
            "Ferramentas Microsoft",
            "Utilitarios",
            "Suporte Remoto",
            "Comunicacao",
        ]
    )
