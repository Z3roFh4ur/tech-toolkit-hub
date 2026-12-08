from app.models.enums import InstallState
from app.models.tool import ToolDefinition
from app.repositories.state_repository import UserStateRepository
from app.repositories.tools_repository import ToolCatalogRepository


class CatalogService:
    def __init__(
        self,
        tools_repository: ToolCatalogRepository,
        state_repository: UserStateRepository,
        preferred_categories: list[str],
    ) -> None:
        self.tools_repository = tools_repository
        self.state_repository = state_repository
        self.preferred_categories = preferred_categories

    # Junta o catalogo (ficheiro) com os favoritos do utilizador (estado local).
    def load_catalog(self) -> list[ToolDefinition]:
        tools = self.tools_repository.load_tools()
        favorites = self.state_repository.load_favorites()
        for tool in tools:
            tool.favorite = tool.tool_id in favorites
            if tool.status.value == "unknown":
                tool.status = InstallState.AVAILABLE
                tool.last_message = "Pronto para instalar."
        return tools

    # Categorias presentes no catalogo, na ordem preferida (config.py) + o resto por ordem alfabetica.
    def get_categories(self, tools: list[ToolDefinition]) -> list[str]:
        seen = {tool.category for tool in tools}
        ordered = [category for category in self.preferred_categories if category in seen]
        extras = sorted(seen - set(ordered))
        return ordered + extras
