"""Verificacao rapida sem GUI: catalogo, providers e comandos (dry-run).

Nao executa nenhum comando real - so constroi os argumentos que seriam
passados ao subprocess, para apanhar cedo ferramentas sem provider valido.
"""

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
LOCAL_PACKAGES = PROJECT_ROOT / ".packages"
if LOCAL_PACKAGES.exists():
    sys.path.insert(0, str(LOCAL_PACKAGES))
sys.path.insert(0, str(PROJECT_ROOT))

from app.core import paths  # noqa: E402
from app.models.enums import InstallAction  # noqa: E402
from app.repositories.tools_repository import ToolCatalogRepository  # noqa: E402
from app.repositories.state_repository import UserStateRepository  # noqa: E402
from app.services.installers.registry import InstallerRegistry  # noqa: E402


# Excecoes documentadas: acoes que, por desenho, nao tem comando automatico.
# (ver docs/dificuldades_instalacao_automatica.txt)
ACOES_SEM_SUPORTE_ESPERADAS = {
    ("hyper-v-enable", InstallAction.UNINSTALL),  # ativa uma funcionalidade do Windows, nao instala software
}


def main() -> int:
    tools_repository = ToolCatalogRepository(paths.CATALOG_FILE)
    tools = tools_repository.load_tools()
    print(f"Catalogo carregado: {len(tools)} ferramentas.")

    registry = InstallerRegistry()
    errors: list[str] = []

    for tool in tools:
        method = tool.primary_method
        if method is None:
            errors.append(f"[{tool.tool_id}] sem metodo de instalacao configurado.")
            continue

        provider = registry.get_provider(method.type)
        if provider is None:
            errors.append(f"[{tool.tool_id}] provider nao implementado para {method.type.value}.")
            continue

        for action in (InstallAction.INSTALL, InstallAction.UPDATE, InstallAction.UNINSTALL):
            if (tool.tool_id, action) in ACOES_SEM_SUPORTE_ESPERADAS:
                continue
            try:
                command = provider.build_command(tool, method, action)
                if not command or not isinstance(command, list):
                    raise ValueError("build_command devolveu um comando vazio/invalido.")
            except Exception as error:  # noqa: BLE001 - queremos apanhar tudo aqui
                errors.append(f"[{tool.tool_id}] falha ao construir comando ({action.value}): {error}")

    state_repository = UserStateRepository(paths.FAVORITES_FILE)
    favorites = state_repository.load_favorites()
    state_repository.save_favorites(favorites)
    print(f"Estado de favoritos OK ({len(favorites)} guardados).")

    if errors:
        print(f"\n{len(errors)} problema(s) encontrado(s):")
        for error in errors:
            print(f"  - {error}")
        return 1

    print("OK - todas as ferramentas resolvem provider e comando para install/update/uninstall.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
