import ctypes
import os
import sys
from pathlib import Path


# True se o processo atual ja corre com privilegios de Administrador.
def is_admin() -> bool:
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except OSError:
        return False


def is_writable_by_current_user(directory: Path) -> bool:
    """Testa se a pasta atual e gravavel sem privilegios de administrador."""
    probe = directory / f".ttk_write_check_{os.getpid()}.tmp"
    try:
        probe.write_bytes(b"")
    except OSError:
        return False
    try:
        probe.unlink()
    except OSError:
        pass
    return True


# Mostra um aviso antes de elevar se a pasta da app for gravavel por um utilizador normal.
def warn_if_insecure_location(directory: Path) -> None:
    if not is_writable_by_current_user(directory):
        return

    ctypes.windll.user32.MessageBoxW(
        None,
        f"Esta pasta ({directory}) pode ser escrita sem privilegios de administrador.\n\n"
        "Se outro programa a correr com esta conta alterou ficheiros aqui antes de "
        "elevares a app, esse codigo passa a correr como Administrador.\n\n"
        "Recomendado: mover a aplicacao para uma pasta protegida (ex: Program Files) "
        "para uso continuado.",
        "Tech Toolkit Hub - aviso de seguranca",
        0x30,
    )


def relaunch_as_admin() -> bool:
    """Relanca o processo atual elevado. Devolve False se o pedido falhou/foi recusado."""
    if getattr(sys, "frozen", False):
        target = sys.executable
        working_dir = str(Path(sys.executable).resolve().parent)
        command_line = " ".join(f'"{arg}"' for arg in sys.argv[1:])
    else:
        script = str(Path(sys.argv[0]).resolve())
        working_dir = str(Path(script).resolve().parent)
        target = sys.executable
        params = " ".join(f'"{arg}"' for arg in sys.argv[1:])
        command_line = f'"{script}" {params}'.strip()

    result = ctypes.windll.shell32.ShellExecuteW(None, "runas", target, command_line, working_dir, 1)
    return int(result) > 32
