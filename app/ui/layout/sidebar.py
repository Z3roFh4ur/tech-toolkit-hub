import customtkinter as ctk

from app.core.theme import CATEGORY_ICONS, COLORS


# Menu de navegacao: Dashboard/Favoritos + uma linha por categoria do catalogo.
class SidebarNavigation(ctk.CTkFrame):
    _TOP_LEVEL = ("Dashboard", "Favoritos")  # ficam sempre no topo, antes do separador

    def __init__(self, master, on_select) -> None:
        super().__init__(
            master,
            fg_color=COLORS["sidebar_bg"],
            corner_radius=8,
            width=232,
            border_width=1,
            border_color=COLORS["border"],
        )
        self.on_select = on_select
        self.grid_rowconfigure(3, weight=1)
        self.grid_propagate(False)

        self.brand = ctk.CTkLabel(
            self,
            text="TECH TOOLKIT",
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color=COLORS["accent"],
        )
        self.brand.grid(row=0, column=0, sticky="w", padx=16, pady=(18, 2))

        self.title = ctk.CTkLabel(
            self,
            text="Package Hub",
            font=ctk.CTkFont(size=25, weight="bold"),
            text_color=COLORS["text"],
        )
        self.title.grid(row=1, column=0, sticky="w", padx=16, pady=(0, 4))

        self.subtitle = ctk.CTkLabel(
            self,
            text="Ferramentas para tecnicos e admins",
            font=ctk.CTkFont(size=12),
            text_color=COLORS["muted"],
        )
        self.subtitle.grid(row=2, column=0, sticky="w", padx=16, pady=(0, 14))

        self.buttons_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.buttons_frame.grid(row=3, column=0, sticky="nsew", padx=10, pady=(0, 12))
        self.buttons_frame.grid_columnconfigure(0, weight=1)

        self._buttons: dict[str, ctk.CTkButton] = {}
        self._button_signatures: dict[str, tuple] = {}
        self._divider: ctk.CTkFrame | None = None

    # Redesenha a lista de botoes, reaproveitando os que ja existem (so cria/destroi os que mudaram).
    def render_items(self, items: list[str], active_item: str, category_stats: list[dict[str, str | int]]) -> None:
        stats_by_name = {item["name"]: item for item in category_stats}
        items_set = set(items)

        # Remove botoes de categorias que ja nao existem.
        for name in list(self._buttons):
            if name not in items_set:
                self._buttons.pop(name).destroy()
                self._button_signatures.pop(name, None)

        needs_divider = any(entry not in self._TOP_LEVEL for entry in items)
        if needs_divider and self._divider is None:
            self._divider = ctk.CTkFrame(self.buttons_frame, fg_color=COLORS["border"], height=1)
        elif not needs_divider and self._divider is not None:
            self._divider.destroy()
            self._divider = None

        row = 0
        for item in items:
            if row == len(self._TOP_LEVEL) and self._divider is not None:
                self._divider.grid(row=row, column=0, sticky="ew", pady=(6, 8))
                row += 1

            selected = item == active_item
            count = stats_by_name.get(item, {}).get("total", "")
            label = f"{CATEGORY_ICONS.get(item, 'APP')}  {item}"
            if count != "":
                label = f"{label}  {count}"

            button = self._buttons.get(item)
            if button is None:
                button = ctk.CTkButton(
                    self.buttons_frame,
                    anchor="w",
                    height=40,
                    corner_radius=8,
                    command=lambda value=item: self.on_select(value),
                )
                self._buttons[item] = button

            signature = (label, selected)
            if self._button_signatures.get(item) != signature:
                self._button_signatures[item] = signature
                button.configure(
                    text=label,
                    fg_color=COLORS["selection"] if selected else "transparent",
                    hover_color=COLORS["surface_alt"],
                    border_width=1 if selected else 0,
                    border_color=COLORS["accent"] if selected else COLORS["border"],
                    text_color=COLORS["text"] if selected else COLORS["muted"],
                    font=ctk.CTkFont(size=13, weight="bold" if selected else "normal"),
                )
            button.grid(row=row, column=0, sticky="ew", pady=3)
            row += 1
