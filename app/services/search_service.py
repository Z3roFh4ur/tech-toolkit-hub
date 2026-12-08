from app.models.tool import ToolDefinition


# Combina os filtros da UI (categoria/vista, texto de pesquisa, estado) numa
# unica lista ordenada - usado pelo catalogo sempre que algo muda.
class SearchService:
    def filter_tools(
        self,
        tools: list[ToolDefinition],
        active_view: str,
        query: str,
        status_filter: str = "Todos",
    ) -> list[ToolDefinition]:
        filtered = tools

        if active_view == "Favoritos":
            filtered = [tool for tool in filtered if tool.favorite]
        elif active_view != "Dashboard":
            filtered = [tool for tool in filtered if tool.category == active_view]

        if query.strip():
            filtered = [tool for tool in filtered if tool.matches(query)]

        if status_filter != "Todos":
            filtered = [tool for tool in filtered if self._matches_status(tool, status_filter)]

        # Favoritas e em destaque primeiro, depois por categoria/nome.
        return sorted(
            filtered,
            key=lambda tool: (
                not tool.favorite,
                not tool.featured,
                tool.category.lower(),
                tool.name.lower(),
            ),
        )

    # Traduz o filtro do segmented button (header) para as condicoes reais no InstallState.
    def _matches_status(self, tool: ToolDefinition, status_filter: str) -> bool:
        if status_filter == "Instaladas":
            return bool(tool.installed) or tool.status.value in {"installed", "success"}
        if status_filter == "Atualizacoes":
            return tool.status.value == "update_available"
        if status_filter == "Pendentes":
            return tool.status.value in {"available", "unknown", "unsupported"}
        if status_filter == "Erros":
            return tool.status.value == "failed"
        return True
