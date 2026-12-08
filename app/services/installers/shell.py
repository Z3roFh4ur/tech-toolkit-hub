from app.models.enums import InstallAction
from app.models.tool import InstallMethod, ToolDefinition
from app.services.installers.base import InstallerProvider


# Ferramentas instaladas via Chocolatey em vez de winget.
class ChocolateyInstallerProvider(InstallerProvider):
    def build_command(
        self, tool: ToolDefinition, method: InstallMethod, action: InstallAction = InstallAction.INSTALL
    ) -> list[str]:
        package_id = method.package_id or tool.winget_id
        if not package_id:
            raise ValueError(f"Ferramenta {tool.name} sem package id para Chocolatey.")
        verb = {"install": "install", "update": "upgrade", "uninstall": "uninstall"}[action.value]
        return ["choco", verb, package_id, "-y", *method.arguments]


# Corre um script/comando PowerShell (method.path ou method.command).
class PowerShellInstallerProvider(InstallerProvider):
    def build_command(
        self, tool: ToolDefinition, method: InstallMethod, action: InstallAction = InstallAction.INSTALL
    ) -> list[str]:
        if action == InstallAction.UNINSTALL:
            # So desinstala se o catalogo definir um comando proprio para isso.
            if method.uninstall_command:
                return [
                    "powershell",
                    "-NoProfile",
                    "-ExecutionPolicy",
                    "Bypass",
                    "-Command",
                    method.uninstall_command,
                    *method.arguments,
                ]
            raise ValueError(f"{tool.name} nao suporta desinstalacao automatica; usa 'Aplicativos e recursos' do Windows.")

        if method.path:
            return ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", method.path, *method.arguments]

        if method.command:
            return [
                "powershell",
                "-NoProfile",
                "-ExecutionPolicy",
                "Bypass",
                "-Command",
                method.command,
                *method.arguments,
            ]

        raise ValueError(f"Ferramenta {tool.name} sem script PowerShell valido.")


# Corre um .bat/.cmd local diretamente.
class BatchInstallerProvider(InstallerProvider):
    def build_command(
        self, tool: ToolDefinition, method: InstallMethod, action: InstallAction = InstallAction.INSTALL
    ) -> list[str]:
        if not method.path:
            raise ValueError(f"Ferramenta {tool.name} sem ficheiro batch configurado.")
        return [method.path, *method.arguments]


# Corre um instalador .exe/.msi ja presente em disco.
class LocalInstallerProvider(InstallerProvider):
    def build_command(
        self, tool: ToolDefinition, method: InstallMethod, action: InstallAction = InstallAction.INSTALL
    ) -> list[str]:
        if not method.path:
            raise ValueError(f"Ferramenta {tool.name} sem instalador local configurado.")
        return [method.path, *method.arguments]


# Sem instalador de todo - so abre a homepage no browser para o utilizador descarregar.
class UrlInstallerProvider(InstallerProvider):
    def build_command(
        self, tool: ToolDefinition, method: InstallMethod, action: InstallAction = InstallAction.INSTALL
    ) -> list[str]:
        url = method.url or tool.homepage
        if not url:
            raise ValueError(f"Ferramenta {tool.name} sem URL configurado.")
        return ["powershell", "-NoProfile", "-Command", f"Start-Process '{url}'"]
