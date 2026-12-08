import customtkinter as ctk

from app.core.theme import COLORS
from app.ui.widgets.category_card import CategoryCard
from app.ui.widgets.stat_card import StatCard

_CATEGORY_COLUMNS = 3
_STAT_ACCENTS = [COLORS["accent"], COLORS["success"], COLORS["warning"], COLORS["info"]]


# Pagina inicial: 4 cartoes de resumo + grelha de cartoes por categoria.
class DashboardPage(ctk.CTkFrame):
    def __init__(self, master, on_toggle_category, on_open_category) -> None:
        super().__init__(master, fg_color="transparent")
        self.on_toggle_category = on_toggle_category
        self.on_open_category = on_open_category
        self.grid_columnconfigure(0, weight=1)

        stats_row = ctk.CTkFrame(self, fg_color="transparent")
        stats_row.grid(row=0, column=0, sticky="ew")
        for column in range(4):
            stats_row.grid_columnconfigure(column, weight=1)

        self.cards: list[StatCard] = []
        for column in range(4):
            card = StatCard(stats_row)
            card.grid(row=0, column=column, sticky="ew", padx=(0 if column == 0 else 6, 6), pady=(0, 12))
            self.cards.append(card)

        section_title = ctk.CTkLabel(
            self,
            text="Categorias",
            font=ctk.CTkFont(size=16, weight="bold"),
            text_color=COLORS["text"],
        )
        section_title.grid(row=1, column=0, sticky="w", pady=(6, 8))

        self.categories_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.categories_frame.grid(row=2, column=0, sticky="ew")
        for column in range(_CATEGORY_COLUMNS):
            self.categories_frame.grid_columnconfigure(column, weight=1)

        self._category_cards: dict[str, CategoryCard] = {}

    def set_stats(self, stats: list[dict[str, str]]) -> None:
        for card, stat, accent in zip(self.cards, stats, _STAT_ACCENTS):
            card.set_value(
                title=str(stat["title"]),
                value=str(stat["value"]),
                caption=str(stat.get("caption", "")),
                accent=accent,
            )

    # Cria um CategoryCard por categoria na 1a vez; depois so atualiza os numeros (card.refresh).
    def set_categories(self, categories: list[dict]) -> None:
        for index, data in enumerate(categories):
            name = str(data["name"])
            card = self._category_cards.get(name)
            if card is None:
                card = CategoryCard(
                    self.categories_frame,
                    category=name,
                    on_toggle=self.on_toggle_category,
                    on_open=self.on_open_category,
                )
                self._category_cards[name] = card
                card.grid(
                    row=index // _CATEGORY_COLUMNS,
                    column=index % _CATEGORY_COLUMNS,
                    sticky="nsew",
                    padx=6,
                    pady=6,
                )
            card.refresh(
                total=int(data["total"]),
                installed=int(data["installed"]),
                selected=int(data["selected"]),
                all_selected=bool(data["all_selected"]),
            )
