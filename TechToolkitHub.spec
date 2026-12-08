# -*- mode: python ; coding: utf-8 -*-
from pathlib import Path

PROJECT_ROOT = Path(SPECPATH)
PACKAGES_DIR = PROJECT_ROOT / ".packages"

a = Analysis(
    ["main.py"],
    pathex=[str(PACKAGES_DIR)],
    binaries=[],
    # Catalogo/icones vao dentro do proprio exe (--onefile), para nao ser preciso
    # copiar as pastas data/ e assets/ ao lado - o exe passa a bastar-se a si
    # proprio. paths.py ja sabe ler daqui (sys._MEIPASS) quando a app corre frozen.
    datas=[
        (str(PROJECT_ROOT / "data"), "data"),
        (str(PROJECT_ROOT / "assets"), "assets"),
    ],
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

# --onefile: tudo (codigo, DLLs, data/, assets/) embutido num unico .exe que se
# auto-extrai para uma pasta temporaria ao arrancar. Antes disto era --onedir
# (exclude_binaries=True + COLLECT), que exigia copiar data/assets a mao para
# junto do exe depois de cada build.
exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name="TechToolkitHub",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    uac_admin=True,
)
