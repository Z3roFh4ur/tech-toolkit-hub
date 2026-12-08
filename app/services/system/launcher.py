import os
import re
import shutil
import winreg
from pathlib import Path

from app.models.tool import ToolDefinition

# Descobre o executavel de uma ferramenta ja instalada, para o botao "Abrir":
# tenta um atalho do Menu Iniciar e depois o registo de Programas/Funcionalidades.

# Chaves do registo onde o Windows lista os programas instalados.
_UNINSTALL_ROOTS = [
    (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall"),
    (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall"),
    (winreg.HKEY_CURRENT_USER, r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall"),
]

# Apps MSIX/Store (sem atalho nem registo tradicional) resolvidas via PATH.
_KNOWN_PATH_ALIASES: dict[str, str] = {
    "Microsoft.WindowsTerminal": "wt.exe",
    "Microsoft.WSL": "wsl.exe",
    "Microsoft.PowerShell": "pwsh.exe",
}

# Apps cujo nome no Add/Remove Programs nao bate certo com o nome do catalogo
# (rebrandings, ex: OWASP ZAP passou a listar-se como "Zed Attack Proxy by Checkmarx").
_KNOWN_DISPLAY_NAME_ALIASES: dict[str, str] = {
    "ZAP.ZAP": "zedattackproxy",
}

# Ficheiros que nunca sao o executavel principal, mesmo sendo o maior .exe na pasta.
_EXE_NAME_BLOCKLIST = ("uninstall", "unins000", "unins001", "setup", "installer")

# Atalhos que nunca sao o atalho principal, mesmo que o nome contenha o da ferramenta.
_SHORTCUT_NAME_BLOCKLIST = ("uninstall", "desinstalar", "remover", "readme", "website", "help")


# Tira espacos/pontuacao para comparar nomes sem depender de formatacao exata.
def _normalize(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", text.lower())


# Pastas onde o Windows guarda os atalhos do Menu Iniciar (todo o PC + so este utilizador).
def _start_menu_dirs() -> list[Path]:
    dirs: list[Path] = []
    program_data = os.environ.get("ProgramData")
    if program_data:
        dirs.append(Path(program_data) / "Microsoft" / "Windows" / "Start Menu" / "Programs")
    appdata = os.environ.get("APPDATA")
    if appdata:
        dirs.append(Path(appdata) / "Microsoft" / "Windows" / "Start Menu" / "Programs")
    return dirs


def find_shortcut(tool_name: str) -> Path | None:
    normalized_target = _normalize(tool_name)
    if not normalized_target:
        return None

    # Guarda todos os candidatos e escolhe o de comprimento mais proximo do alvo,
    # em vez do primeiro encontrado (ordem de pasta e arbitraria e pode ser pior match).
    best_match: Path | None = None
    best_diff = None
    for base_dir in _start_menu_dirs():
        if not base_dir.exists():
            continue
        for shortcut in base_dir.rglob("*.lnk"):
            normalized_name = _normalize(shortcut.stem)
            if not normalized_name:
                continue
            if normalized_name == normalized_target:
                return shortcut
            if any(word in normalized_name for word in _SHORTCUT_NAME_BLOCKLIST):
                continue
            matches = (
                (len(normalized_target) >= 4 and normalized_target in normalized_name)
                or (len(normalized_name) >= 4 and normalized_name in normalized_target)
            )
            if not matches:
                continue
            diff = abs(len(normalized_name) - len(normalized_target))
            if best_diff is None or diff < best_diff:
                best_match = shortcut
                best_diff = diff
    return best_match


# Percorre as entradas de "Programas e Funcionalidades" nas 3 chaves de registo acima.
def _iter_uninstall_entries():
    for hive, subkey in _UNINSTALL_ROOTS:
        try:
            root = winreg.OpenKey(hive, subkey)
        except OSError:
            continue
        with root:
            index = 0
            while True:
                try:
                    child_name = winreg.EnumKey(root, index)
                except OSError:
                    break
                index += 1
                try:
                    with winreg.OpenKey(root, child_name) as child:
                        values: dict[str, str] = {}
                        value_index = 0
                        while True:
                            try:
                                name, data, _ = winreg.EnumValue(child, value_index)
                            except OSError:
                                break
                            values[name] = data
                            value_index += 1
                        yield values
                except OSError:
                    continue


def _best_exe_in(directory: Path) -> Path | None:
    if not directory.exists() or not directory.is_dir():
        return None
    executables = sorted(directory.glob("*.exe"), key=lambda path: path.stat().st_size, reverse=True)
    if not executables:
        return None

    # Evita apanhar o uninstaller/instalador quando e maior que o programa principal.
    filtered = [exe for exe in executables if not any(word in exe.stem.lower() for word in _EXE_NAME_BLOCKLIST)]
    return filtered[0] if filtered else executables[0]


# Procura a ferramenta no registo por nome ou por package id, e devolve o seu executavel.
def find_install_location(tool: ToolDefinition) -> Path | None:
    normalized_target = _normalize(tool.name)
    package_hint = (tool.winget_id or "").lower()

    for values in _iter_uninstall_entries():
        display_name = str(values.get("DisplayName", ""))
        display_icon = str(values.get("DisplayIcon", ""))
        install_location = values.get("InstallLocation")

        normalized_display = _normalize(display_name)
        alias = _KNOWN_DISPLAY_NAME_ALIASES.get(tool.winget_id or "")
        matches_name = bool(normalized_display) and bool(normalized_target) and (
            normalized_display == normalized_target
            or (len(normalized_target) >= 4 and normalized_target in normalized_display)
            or (len(normalized_display) >= 4 and normalized_display in normalized_target)
            or (alias is not None and alias in normalized_display)
        )
        matches_package = bool(package_hint) and bool(display_icon) and package_hint in display_icon.lower()

        if not (matches_name or matches_package):
            continue

        if install_location:
            candidate = _best_exe_in(Path(install_location))
            if candidate:
                return candidate

        if display_icon:
            icon_path = display_icon.split(",")[0].strip('"')
            candidate = Path(icon_path)
            if candidate.suffix.lower() == ".exe" and candidate.exists():
                return candidate

            # O icon nem sempre e o executavel; tenta o exe na mesma pasta.
            fallback = _best_exe_in(candidate.parent)
            if fallback:
                return fallback

    return None


def resolve_launch_target(tool: ToolDefinition) -> Path | None:
    # Apps MSIX conhecidas vao direto ao alias de PATH: evita apanhar um atalho
    # antigo/ambiguo (ex: "PowerShell" a corresponder a "Windows PowerShell ISE").
    alias = _KNOWN_PATH_ALIASES.get(tool.winget_id or "")
    if alias:
        resolved = shutil.which(alias)
        if resolved:
            return Path(resolved)

    shortcut = find_shortcut(tool.name)
    if shortcut is not None:
        return shortcut

    install_location = find_install_location(tool)
    if install_location is not None:
        return install_location

    return None
