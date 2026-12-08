import json
from pathlib import Path


# Persiste os favoritos do utilizador em disco (data/state/favorites.json).
class UserStateRepository:
    def __init__(self, state_path: Path) -> None:
        self.state_path = state_path
        self.state_path.parent.mkdir(parents=True, exist_ok=True)
        if not self.state_path.exists():
            self.save_favorites(set())  # cria o ficheiro vazio na primeira execucao

    def load_favorites(self) -> set[str]:
        with self.state_path.open("r", encoding="utf-8") as file:
            payload = json.load(file)
        return set(payload.get("favorites", []))

    def save_favorites(self, favorites: set[str]) -> None:
        payload = {"favorites": sorted(favorites)}
        with self.state_path.open("w", encoding="utf-8") as file:
            json.dump(payload, file, indent=2)
