import subprocess
import time

from app.models.enums import InstallMethodType, InstallState
from app.models.tool import ToolDefinition
from app.services.log_service import LogService

# Le o output de "winget list"/"winget upgrade" e atualiza o estado das ferramentas.

# Titulos das colunas variam por idioma/versao do winget; comparacao case-insensitive.
_COLUMN_SYNONYMS: dict[str, tuple[str, ...]] = {
    "Name": ("name", "nome"),
    "Id": ("id",),
    "Version": ("version", "versão"),
    "Available": ("available", "disponível"),
    "Source": ("source", "origem"),
}


# Acha em que posicao (coluna de texto) cada campo comeca, pela linha de cabecalho.
def _parse_columns(header_line: str) -> dict[str, tuple[int, int | None]]:
    lowered = header_line.lower()
    positions: list[tuple[int, str]] = []
    for canonical, synonyms in _COLUMN_SYNONYMS.items():
        for word in synonyms:
            idx = lowered.find(word)
            if idx != -1:
                positions.append((idx, canonical))
                break
    positions.sort()

    # A coluna N vai da sua posicao ate a posicao da coluna seguinte.
    columns: dict[str, tuple[int, int | None]] = {}
    for index, (start, name) in enumerate(positions):
        end = positions[index + 1][0] if index + 1 < len(positions) else None
        columns[name] = (start, end)
    return columns


# So e cabecalho se tiver Nome, Id e Versao juntos (evita apanhar outra linha qualquer).
def _is_header_line(line: str) -> bool:
    lowered = line.lower()
    has_name = any(word in lowered for word in _COLUMN_SYNONYMS["Name"])
    has_id = any(word in lowered for word in _COLUMN_SYNONYMS["Id"])
    has_version = any(word in lowered for word in _COLUMN_SYNONYMS["Version"])
    return has_name and has_id and has_version


# Converte a tabela de texto do winget numa lista de dicts {coluna: valor}.
def _parse_table(output: str) -> list[dict[str, str]]:
    lines = output.splitlines()
    header_index = None
    for index, line in enumerate(lines):
        if _is_header_line(line):
            header_index = index
            break
    if header_index is None:
        return []

    columns = _parse_columns(lines[header_index])
    if "Id" not in columns:
        return []

    rows: list[dict[str, str]] = []
    for line in lines[header_index + 1 :]:
        # Ignora linhas em branco e a linha de "----" separadora.
        if not line.strip() or set(line.strip()) <= {"-"}:
            continue

        row: dict[str, str] = {}
        for name, (start, end) in columns.items():
            if start >= len(line):
                value = ""
            else:
                value = line[start:end].strip() if end is not None else line[start:].strip()
            row[name] = value

        # Id com espaco = linha quebrada/sem pacote real associado; descarta.
        package_id = row.get("Id", "")
        if not package_id or " " in package_id:
            continue
        rows.append(row)

    return rows


class DetectionService:
    def __init__(self, log_service: LogService) -> None:
        self.log_service = log_service

    def refresh_installation_state(self, tools: list[ToolDefinition]) -> tuple[bool, str | None]:
        # Instante de referencia para o filtro de dados desatualizados em _is_stale.
        snapshot_started_at = time.monotonic()

        # Sem winget nao ha deteccao possivel; marca tudo como "manual".
        if not self._winget_available():
            for tool in tools:
                if tool.status not in {InstallState.INSTALLING, InstallState.QUEUED} and self._is_stale(
                    tool, snapshot_started_at
                ):
                    tool.status = InstallState.UNSUPPORTED
                    tool.installed = None
            return False, "Winget indisponivel no ambiente atual."

        # So 2 consultas ao winget no total, reaproveitadas para todas as ferramentas.
        installed_output = self._run_winget(["list", "--accept-source-agreements"])
        upgrade_output = self._run_winget(["upgrade", "--accept-source-agreements"])

        installed_rows = _parse_table(installed_output) if installed_output is not None else []
        upgrade_rows = _parse_table(upgrade_output) if upgrade_output is not None else []

        # Sets/dicts por package id para lookup rapido no loop abaixo.
        installed_ids = {row["Id"].lower() for row in installed_rows}
        upgrade_ids = {row["Id"].lower() for row in upgrade_rows}
        installed_versions = {row["Id"].lower(): row.get("Version", "") for row in installed_rows}
        available_versions = {row["Id"].lower(): row.get("Available", "") for row in upgrade_rows}

        checked = 0
        for tool in tools:
            method = tool.primary_method
            if method is None:
                tool.status = InstallState.UNSUPPORTED
                tool.installed = None
                continue

            # Deteccao so cobre winget; outros metodos ficam sempre "disponivel".
            if method.type != InstallMethodType.WINGET:
                tool.status = InstallState.AVAILABLE
                tool.installed = None
                continue

            package_id = (method.package_id or tool.winget_id or "").lower()
            installed = bool(package_id) and package_id in installed_ids
            tool.installed = installed
            tool.installed_version = installed_versions.get(package_id) or None if installed else None

            # Nao pisa uma instalacao/atualizacao mais recente que ainda esta a decorrer.
            if tool.status not in {InstallState.INSTALLING, InstallState.QUEUED} and self._is_stale(
                tool, snapshot_started_at
            ):
                has_update = installed and package_id in upgrade_ids
                tool.available_version = available_versions.get(package_id) or None if has_update else None
                tool.status = (
                    InstallState.UPDATE_AVAILABLE
                    if has_update
                    else InstallState.INSTALLED if installed else InstallState.AVAILABLE
                )
                tool.progress = 1.0 if installed else 0.0
                tool.last_message = (
                    "Atualizacao disponivel."
                    if has_update
                    else "Instalado." if installed else "Nao instalado."
                )
            checked += 1

        self.log_service.info(f"Deteccao concluida para {checked} ferramentas (2 consultas winget).")
        return True, None

    @staticmethod
    def _is_stale(tool: ToolDefinition, snapshot_started_at: float) -> bool:
        # Os dados desta deteccao nao valem mais do que uma acao mais recente na propria ferramenta.
        return tool.last_action_at is None or tool.last_action_at <= snapshot_started_at

    # Teste rapido ("winget --version") antes de gastar tempo com list/upgrade.
    def _winget_available(self) -> bool:
        try:
            completed = subprocess.run(
                ["winget", "--version"],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="ignore",
                timeout=20,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
        except (FileNotFoundError, subprocess.SubprocessError, OSError):
            return False
        return completed.returncode == 0

    # Corre um comando winget e devolve o stdout; None se falhar.
    def _run_winget(self, args: list[str]) -> str | None:
        try:
            completed = subprocess.run(
                ["winget", *args],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="ignore",
                timeout=90,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
        except (FileNotFoundError, subprocess.SubprocessError, OSError) as error:
            self.log_service.warning(f"Falha ao correr 'winget {' '.join(args)}': {error}")
            return None
        return completed.stdout
