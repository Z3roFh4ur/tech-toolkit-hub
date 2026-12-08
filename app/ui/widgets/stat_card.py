import customtkinter as ctk

from app.core.theme import COLORS


# Um dos 4 cartoes de numero no topo do Dashboard (ex: "Instaladas: 18").
class StatCard(ctk.CTkFrame):
    def __init__(self, master) -> None:
        super().__init__(
            master,
            fg_color=COLORS["surface"],
            corner_radius=8,
            border_width=1,
            border_color=COLORS["border"],
        )
        self.grid_columnconfigure(1, weight=1)

        self.accent_dot = ctk.CTkLabel(
            self, text="", width=8, height=8, corner_radius=4, fg_color=COLORS["accent"]
        )
        self.accent_dot.grid(row=0, column=0, sticky="w", padx=(16, 6), pady=(14, 4))

        self.title_label = ctk.CTkLabel(
            self,
            text="Titulo",
            anchor="w",
            font=ctk.CTkFont(size=12),
            text_color=COLORS["muted"],
        )
        self.title_label.grid(row=0, column=1, sticky="w", pady=(14, 4))

        self.value_label = ctk.CTkLabel(
            self,
            text="0",
            anchor="w",
            font=ctk.CTkFont(size=30, weight="bold"),
            text_color=COLORS["text"],
        )
        self.value_label.grid(row=1, column=0, columnspan=2, sticky="w", padx=16, pady=(0, 14))

        self.caption_label = ctk.CTkLabel(
            self,
            text="",
            anchor="w",
            font=ctk.CTkFont(size=11),
            text_color=COLORS["subtle"],
        )
        self.caption_label.grid(row=2, column=0, columnspan=2, sticky="w", padx=16, pady=(0, 12))
        self._last_signature: tuple | None = None

    def set_value(self, title: str, value: str, caption: str = "", accent: str = COLORS["accent"]) -> None:
        signature = (title, value, caption, accent)
        if signature == self._last_signature:
            return
        self._last_signature = signature

        self.title_label.configure(text=title)
        self.value_label.configure(text=value, text_color=accent)
        self.caption_label.configure(text=caption)
        self.accent_dot.configure(fg_color=accent)
