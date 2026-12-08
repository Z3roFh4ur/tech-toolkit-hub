import customtkinter as ctk
from PIL import Image

from app.core import paths

_ICONS_DIR = paths.ASSETS_DIR / "icons"
_cache: dict[tuple[str, int], ctk.CTkImage | None] = {}  # (tool_id, size) -> imagem ja carregada


# Carrega assets/icons/<tool_id>.png (uma vez, por tamanho); None se nao existir/for invalido.
def get_icon(tool_id: str, size: int = 40) -> ctk.CTkImage | None:
    key = (tool_id, size)
    if key in _cache:
        return _cache[key]

    path = _ICONS_DIR / f"{tool_id}.png"
    icon: ctk.CTkImage | None = None
    if path.exists():
        try:
            image = Image.open(path).convert("RGBA")
            icon = ctk.CTkImage(light_image=image, dark_image=image, size=(size, size))
        except OSError:
            icon = None

    _cache[key] = icon
    return icon
