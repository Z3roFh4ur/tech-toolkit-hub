import json
from pathlib import Path

from app.models.tool import ToolDefinition


# Le o catalogo (data/tools/catalog.json) e devolve os ToolDefinition.
class ToolCatalogRepository:
    def __init__(self, catalog_path: Path) -> None:
        self.catalog_path = catalog_path

    def load_tools(self) -> list[ToolDefinition]:
        with self.catalog_path.open("r", encoding="utf-8") as file:
            payload = json.load(file)

        return [ToolDefinition.from_dict(item) for item in payload.get("tools", [])]
