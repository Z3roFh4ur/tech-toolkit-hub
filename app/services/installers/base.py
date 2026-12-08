from abc import ABC, abstractmethod

from app.models.enums import InstallAction
from app.models.tool import InstallMethod, ToolDefinition


# Interface comum: cada tipo de metodo (winget, choco, url, ...) tem um provider
# que sabe montar a linha de comando para o subprocess.Popen correr.
class InstallerProvider(ABC):
    @abstractmethod
    def build_command(
        self, tool: ToolDefinition, method: InstallMethod, action: InstallAction = InstallAction.INSTALL
    ) -> list[str]:
        raise NotImplementedError
