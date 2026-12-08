import sys
from pathlib import Path


# PROJECT_ROOT/RESOURCE_ROOT mudam consoante a app corre via "python main.py" ou como exe empacotado.
if getattr(sys, "frozen", False):
    PROJECT_ROOT = Path(sys.executable).resolve().parent
    # Recursos de leitura: usa o bundle --onefile se existir, senao a pasta do exe.
    _bundle_dir = Path(getattr(sys, "_MEIPASS", PROJECT_ROOT))
    RESOURCE_ROOT = _bundle_dir if (_bundle_dir / "data" / "tools" / "catalog.json").exists() else PROJECT_ROOT
else:
    PROJECT_ROOT = Path(__file__).resolve().parents[2]
    RESOURCE_ROOT = PROJECT_ROOT

DATA_DIR = RESOURCE_ROOT / "data"
TOOLS_DIR = DATA_DIR / "tools"
ASSETS_DIR = RESOURCE_ROOT / "assets"
DOCS_DIR = RESOURCE_ROOT / "docs"

# Favoritos ficam sempre junto ao exe, nunca dentro do bundle temporario.
STATE_DIR = PROJECT_ROOT / "data" / "state"

CATALOG_FILE = TOOLS_DIR / "catalog.json"
FAVORITES_FILE = STATE_DIR / "favorites.json"

STATE_DIR.mkdir(parents=True, exist_ok=True)
