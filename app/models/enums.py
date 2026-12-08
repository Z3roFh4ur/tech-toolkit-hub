from enum import Enum


# Estado de uma ferramenta no catalogo (ToolDefinition.status).
class InstallState(str, Enum):
    UNKNOWN = "unknown"
    AVAILABLE = "available"
    INSTALLED = "installed"
    UPDATE_AVAILABLE = "update_available"
    QUEUED = "queued"
    INSTALLING = "installing"
    SUCCESS = "success"
    FAILED = "failed"
    UNSUPPORTED = "unsupported"


# Que provider (app/services/installers/) sabe construir o comando para este metodo.
class InstallMethodType(str, Enum):
    WINGET = "winget"
    CHOCO = "choco"
    URL = "url"
    POWERSHELL = "powershell"
    BATCH = "batch"
    LOCAL = "local"


# Acao pedida numa InstallationTask - muda o verbo do comando (install/upgrade/uninstall).
class InstallAction(str, Enum):
    INSTALL = "install"
    UPDATE = "update"
    UNINSTALL = "uninstall"
