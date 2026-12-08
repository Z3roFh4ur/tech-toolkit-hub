import customtkinter as ctk

from app.core.theme import CATEGORY_COLORS, CATEGORY_ICONS, COLORS


# Cartao de uma categoria no Dashboard, com progresso de instalacao e "selecionar tudo".
class CategoryCard(ctk.CTkFrame):
    def __init__(self, master, category: str, on_toggle, on_open) -> None:
        color = CATEGORY_COLORS.get(category, COLORS["accent_alt"])
        super().__init__(
            master,
            fg_color=COLORS["surface"],
            corner_radius=10,
            border_width=1,
            border_color=color,
        )
        self.category = category
        self.grid_columnconfigure(0, weight=1)

        header_row = ctk.CTkFrame(self, fg_color="transparent")
        header_row.grid(row=0, column=0, sticky="ew", padx=14, pady=(14, 6))
        header_row.grid_columnconfigure(1, weight=1)

        badge = ctk.CTkLabel(
            header_row,
            text=CATEGORY_ICONS.get(category, "APP"),
            width=40,
            height=40,
            corner_radius=10,
            fg_color=COLORS["surface_warm"],
            text_color=color,
            font=ctk.CTkFont(size=12, weight="bold"),
        )
        badge.grid(row=0, column=0, sticky="w")

        name_label = ctk.CTkLabel(
            header_row,
            text=category,
            anchor="w",
            font=ctk.CTkFont(size=15, weight="bold"),
            text_color=COLORS["text"],
        )
        name_label.grid(row=0, column=1, sticky="ew", padx=(10, 0))

        self.count_label = ctk.CTkLabel(
            self,
            text="",
            anchor="w",
            text_color=COLORS["muted"],
            font=ctk.CTkFont(size=11),
        )
        self.count_label.grid(row=1, column=0, sticky="ew", padx=14)

        self.progress = ctk.CTkProgressBar(
            self, height=5, fg_color=COLORS["surface_soft"], progress_color=color
        )
        self.progress.grid(row=2, column=0, sticky="ew", padx=14, pady=(8, 10))

        action_row = ctk.CTkFrame(self, fg_color="transparent")
        action_row.grid(row=3, column=0, sticky="ew", padx=14, pady=(0, 14))
        action_row.grid_columnconfigure(1, weight=1)

        self.select_checkbox = ctk.CTkCheckBox(
            action_row,
            text="Selecionar tudo",
            checkbox_width=18,
            checkbox_height=18,
            onvalue=True,
            offvalue=False,
            fg_color=COLORS["accent"],
            hover_color=COLORS["selection"],
            text_color=COLORS["muted"],
            font=ctk.CTkFont(size=11),
            command=lambda: on_toggle(category),
        )
        self.select_checkbox.grid(row=0, column=0, sticky="w")

        details_button = ctk.CTkButton(
            action_row,
            text="Detalhes",
            width=90,
            height=28,
            corner_radius=7,
            fg_color=COLORS["surface_soft"],
            hover_color=COLORS["surface_alt"],
            text_color=COLORS["text"],
            font=ctk.CTkFont(size=11),
            command=lambda: on_open(category),
        )
        details_button.grid(row=0, column=1, sticky="e")

        self._last_signature: tuple | None = None

    def refresh(self, total: int, installed: int, selected: int, all_selected: bool) -> None:
        # So redesenha se os numeros mudaram.
        signature = (total, installed, selected, all_selected)
        if signature == self._last_signature:
            return
        self._last_signature = signature

        self.count_label.configure(text=f"{installed}/{total} instaladas  ·  {selected} selecionadas")
        self.progress.set((installed / total) if total else 0.0)

        if self.select_checkbox.get() != all_selected:
            if all_selected:
                self.select_checkbox.select()
            else:
                self.select_checkbox.deselect()
