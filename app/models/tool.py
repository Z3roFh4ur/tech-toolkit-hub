from dataclasses import dataclass, field
from typing import Any

from app.models.enums import InstallMethodType, InstallState


# Como instalar/atualizar/remover uma ferramenta (1 por tool, normalmente).
@dataclass(slots=True)
class InstallMethod:
    type: InstallMethodType
    package_id: str | None = None
    command: str | None = None
    path: str | None = None
    url: str | None = None
    source: str | None = None
    uninstall_command: str | None = None
    arguments: list[str] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "InstallMethod":
        return cls(
            type=InstallMethodType(data["type"]),
            package_id=data.get("package_id"),
            command=data.get("command"),
            path=data.get("path"),
            url=data.get("url"),
            source=data.get("source"),
            uninstall_command=data.get("uninstall_command"),
            arguments=list(data.get("arguments", [])),
        )


# Uma entrada do catalogo. Os campos ate "methods" vem do catalog.json e nao
# mudam; os de baixo (installed, status, progress, ...) sao estado em tempo de
# execucao, atualizado pela deteccao e pelas instalacoes.
@dataclass(slots=True)
class ToolDefinition:
    tool_id: str
    name: str
    category: str
    description: str
    icon: str = "APP"
    publisher: str = "Comunidade"
    homepage: str | None = None
    winget_id: str | None = None
    tags: list[str] = field(default_factory=list)
    methods: list[InstallMethod] = field(default_factory=list)
    featured: bool = False
    installed: bool | None = None
    favorite: bool = False
    status: InstallState = InstallState.UNKNOWN
    progress: float = 0.0
    last_message: str = ""
    last_action_at: float | None = None
    installed_version: str | None = None
    available_version: str | None = None

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "ToolDefinition":
        methods = [InstallMethod.from_dict(item) for item in data.get("methods", [])]
        winget_id = data.get("winget_id")

        if winget_id and not methods:
            methods = [InstallMethod(type=InstallMethodType.WINGET, package_id=winget_id)]

        return cls(
            tool_id=data["id"],
            name=data["name"],
            category=data["category"],
            description=data["description"],
            icon=data.get("icon", cls._default_icon(data.get("category", ""))),
            publisher=data.get("publisher", "Comunidade"),
            homepage=data.get("homepage"),
            winget_id=winget_id,
            tags=list(data.get("tags", [])),
            methods=methods,
            featured=bool(data.get("featured", False)),
        )

    @property
    def primary_method(self) -> InstallMethod | None:
        return self.methods[0] if self.methods else None

    # Sigla usada quando o catalogo nao define "icon" explicitamente.
    @staticmethod
    def _default_icon(category: str) -> str:
        return {
            "Rede": "NET",
            "Cyberseguranca": "SEC",
            "Monitorizacao": "MON",
            "Administracao Windows": "WIN",
            "Desenvolvimento": "DEV",
            "Cloud": "CLD",
            "Bases de Dados": "DB",
            "Virtualizacao": "VM",
            "Utilitarios": "UTL",
            "Ferramentas Microsoft": "MS",
            "Suporte Remoto": "RMT",
            "Comunicacao": "COM",
        }.get(category, "APP")

    # Usado pela pesquisa: verifica se a query aparece em nome/categoria/tags/etc.
    def matches(self, query: str) -> bool:
        normalized = query.strip().lower()
        if not normalized:
            return True

        haystack = " ".join(
            [
                self.name,
                self.category,
                self.description,
                self.publisher,
                self.winget_id or "",
                *(tag for tag in self.tags),
            ]
        ).lower()
        return normalized in haystack
