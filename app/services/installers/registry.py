from app.models.enums import InstallMethodType
from app.services.installers.shell import (
    BatchInstallerProvider,
    ChocolateyInstallerProvider,
    LocalInstallerProvider,
    PowerShellInstallerProvider,
    UrlInstallerProvider,
)
from app.services.installers.winget import WingetInstallerProvider


class InstallerRegistry:
    def __init__(self) -> None:
        self._providers = {
            InstallMethodType.WINGET: WingetInstallerProvider(),
            InstallMethodType.CHOCO: ChocolateyInstallerProvider(),
            InstallMethodType.URL: UrlInstallerProvider(),
            InstallMethodType.POWERSHELL: PowerShellInstallerProvider(),
            InstallMethodType.BATCH: BatchInstallerProvider(),
            InstallMethodType.LOCAL: LocalInstallerProvider(),
        }

    # None se o metodo do catalogo nao tiver provider implementado.
    def get_provider(self, method_type: InstallMethodType):
        return self._providers.get(method_type)
