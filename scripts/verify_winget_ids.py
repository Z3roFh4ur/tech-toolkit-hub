"""Confirma, sem instalar nada, que cada winget_id do catalogo existe mesmo no
winget (ou na Microsoft Store). Corre "winget show --id X --exact" por
ferramenta - so consulta o catalogo remoto, nao instala nada.
"""

import subprocess
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
LOCAL_PACKAGES = PROJECT_ROOT / ".packages"
if LOCAL_PACKAGES.exists():
    sys.path.insert(0, str(LOCAL_PACKAGES))
sys.path.insert(0, str(PROJECT_ROOT))

from app.core import paths  # noqa: E402
from app.models.enums import InstallMethodType  # noqa: E402
from app.repositories.tools_repository import ToolCatalogRepository  # noqa: E402


def check_winget_id(package_id: str, source: str | None) -> tuple[bool, str]:
    command = ["winget", "show", "--id", package_id, "--exact", "--accept-source-agreements"]
    if source:
        command.extend(["--source", source])
    try:
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=30,
            encoding="utf-8",
            errors="replace",
        )
    except subprocess.TimeoutExpired:
        return False, "timeout"
    except FileNotFoundError:
        return False, "winget nao encontrado no PATH"

    output = (result.stdout or "") + (result.stderr or "")
    if result.returncode == 0 and "No package found" not in output and "Nenhum pacote encontrado" not in output:
        return True, "OK"
    return False, output.strip().splitlines()[-1] if output.strip() else f"exit={result.returncode}"


def main() -> int:
    tools_repository = ToolCatalogRepository(paths.CATALOG_FILE)
    tools = tools_repository.load_tools()
    print(f"Catalogo: {len(tools)} ferramentas.\n")

    winget_tools = []
    other_tools = []
    for tool in tools:
        method = tool.primary_method
        if method is not None and method.type == InstallMethodType.WINGET:
            winget_tools.append(tool)
        else:
            other_tools.append(tool)

    print(f"{len(winget_tools)} ferramentas via winget/msstore, {len(other_tools)} via outros metodos (url/powershell).\n")

    failures = []
    for index, tool in enumerate(winget_tools, start=1):
        method = tool.primary_method
        package_id = method.package_id or tool.winget_id
        ok, detail = check_winget_id(package_id, method.source)
        status = "OK" if ok else "FALHOU"
        print(f"[{index}/{len(winget_tools)}] {status:6} {tool.tool_id:28} {package_id:40} {'' if ok else detail}")
        if not ok:
            failures.append((tool.tool_id, tool.name, package_id, detail))

    print("\n--- Metodos nao-winget (url/powershell/etc, nao verificados automaticamente) ---")
    for tool in other_tools:
        method = tool.primary_method
        kind = method.type.value if method else "sem metodo"
        print(f"  [{tool.tool_id}] {kind}")

    print(f"\n{len(winget_tools) - len(failures)}/{len(winget_tools)} IDs winget confirmados no catalogo remoto.")
    if failures:
        print(f"\n{len(failures)} ID(s) com problema:")
        for tool_id, name, package_id, detail in failures:
            print(f"  - [{tool_id}] {name} ({package_id}): {detail}")
        return 1

    print("Todos os winget_id resolvem para um pacote real.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
