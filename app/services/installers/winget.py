from app.models.enums import InstallAction
from app.models.tool import InstallMethod, ToolDefinition
from app.services.installers.base import InstallerProvider

_WINGET_VERBS = {
    InstallAction.INSTALL: "install",
    InstallAction.UPDATE: "upgrade",
    InstallAction.UNINSTALL: "uninstall",
}


class WingetInstallerProvider(InstallerProvider):
    def build_command(
        self, tool: ToolDefinition, method: InstallMethod, action: InstallAction = InstallAction.INSTALL
    ) -> list[str]:
        package_id = method.package_id or tool.winget_id
        if not package_id:
            raise ValueError(f"Ferramenta {tool.name} sem package id para winget.")

        command = [
            "winget",
            _WINGET_VERBS[action],
            "--id",
            package_id,
            "--exact",
            "--accept-source-agreements",
            "--silent",
        ]
        if method.source:
            command.extend(["--source", method.source])  # ex: "msstore" para apps da Microsoft Store
        # --accept-package-agreements nao existe/nao e preciso para uninstall.
        if action in (InstallAction.INSTALL, InstallAction.UPDATE):
            command.append("--accept-package-agreements")

        return [*command, *method.arguments]
