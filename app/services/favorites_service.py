from app.repositories.state_repository import UserStateRepository


class FavoritesService:
    def __init__(self, state_repository: UserStateRepository) -> None:
        self.state_repository = state_repository

    # Liga/desliga o favorito e ja grava em disco; devolve o novo valor.
    def toggle(self, tool_id: str, current_value: bool) -> bool:
        favorites = self.state_repository.load_favorites()
        if current_value:
            favorites.discard(tool_id)
        else:
            favorites.add(tool_id)
        self.state_repository.save_favorites(favorites)
        return not current_value
