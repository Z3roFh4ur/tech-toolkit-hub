import sys
from pathlib import Path


LOCAL_PACKAGES = Path(__file__).resolve().parent / ".packages"
if LOCAL_PACKAGES.exists():
    sys.path.insert(0, str(LOCAL_PACKAGES))


from app.bootstrap import build_app


if __name__ == "__main__":
    # A elevacao e pedida logo ao abrir: o exe empacotado (TechToolkitHub.spec,
    # uac_admin=True) tem manifesto "requireAdministrator", por isso o Windows
    # ja mostra o UAC e da o processo como admin antes deste codigo correr.
    # A correr via "python main.py" (sem esse manifesto) a app abre normal e
    # so pede admin no primeiro instalar/atualizar/remover (ver _run_elevated).
    application = build_app()
    application.mainloop()
