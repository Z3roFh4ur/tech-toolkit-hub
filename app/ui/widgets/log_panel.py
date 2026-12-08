import customtkinter as ctk

from app.core.theme import COLORS

_MAX_VISIBLE_ENTRIES = 120

_LEVEL_COLORS = {
    "INFO": COLORS["info"],
    "WARN": COLORS["warning"],
    "ERROR": COLORS["danger"],
}


# Lista de logs no painel direito. So acrescenta linhas novas (nao redesenha
# tudo), a nao ser que os logs mais antigos tenham mudado (ex: limpeza).
class LogPanel(ctk.CTkFrame):
    def __init__(self, master) -> None:
        super().__init__(
            master,
            fg_color=COLORS["surface_alt"],
            corner_radius=8,
            border_width=1,
            border_color=COLORS["border"],
        )
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        title = ctk.CTkLabel(
            self,
            text="Logs",
            font=ctk.CTkFont(size=16, weight="bold"),
            text_color=COLORS["text"],
        )
        title.grid(row=0, column=0, sticky="w", padx=14, pady=(14, 8))

        self.scroll = ctk.CTkScrollableFrame(
            self,
            fg_color=COLORS["surface"],
            corner_radius=6,
            border_width=1,
            border_color=COLORS["border"],
        )
        self.scroll.grid(row=1, column=0, sticky="nsew", padx=14, pady=(0, 14))
        self.scroll.grid_columnconfigure(2, weight=1)

        self._empty_label = ctk.CTkLabel(
            self.scroll,
            text="Sem eventos registados.",
            text_color=COLORS["muted"],
            font=ctk.CTkFont(size=12),
        )

        self._row_count = 0
        self._rendered_entries: list = []

    def set_logs(self, entries) -> None:
        visible = list(entries[-_MAX_VISIBLE_ENTRIES:])
        if visible == self._rendered_entries:
            return

        # Se os logs anteriores continuam iguais e so cresceu, so acrescenta as novas linhas.
        appended = (
            bool(self._rendered_entries)
            and len(visible) > len(self._rendered_entries)
            and visible[: len(self._rendered_entries)] == self._rendered_entries
        )

        if not appended:
            self._clear_rows()

        new_entries = visible[len(self._rendered_entries) :] if appended else visible
        self._rendered_entries = visible

        if not visible:
            self._empty_label.grid(row=0, column=0, columnspan=3, sticky="w", padx=8, pady=8)
            return
        self._empty_label.grid_forget()

        for entry in new_entries:
            self._append_row(entry)

        self._scroll_to_bottom()

    def _append_row(self, entry) -> None:
        row = self._row_count
        self._row_count += 1

        color = _LEVEL_COLORS.get(entry.level, COLORS["muted"])

        badge = ctk.CTkLabel(
            self.scroll,
            text=entry.level,
            width=42,
            corner_radius=5,
            fg_color=color,
            text_color="#101114",
            font=ctk.CTkFont(size=9, weight="bold"),
        )
        badge.grid(row=row, column=0, sticky="w", padx=(6, 6), pady=2)

        timestamp = ctk.CTkLabel(
            self.scroll,
            text=entry.timestamp,
            text_color=COLORS["subtle"],
            font=ctk.CTkFont(family="Consolas", size=10),
        )
        timestamp.grid(row=row, column=1, sticky="w", padx=(0, 8), pady=2)

        message = ctk.CTkLabel(
            self.scroll,
            text=entry.message,
            text_color=COLORS["text"],
            anchor="w",
            justify="left",
            wraplength=210,
            font=ctk.CTkFont(size=11),
        )
        message.grid(row=row, column=2, sticky="ew", padx=(0, 6), pady=2)

    def _clear_rows(self) -> None:
        for child in self.scroll.winfo_children():
            if child is not self._empty_label:
                child.destroy()
        self._row_count = 0

    def _scroll_to_bottom(self) -> None:
        try:
            self.scroll._parent_canvas.update_idletasks()
            self.scroll._parent_canvas.yview_moveto(1.0)
        except Exception:
            pass
