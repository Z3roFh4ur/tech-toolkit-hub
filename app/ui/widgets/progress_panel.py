import customtkinter as ctk

from app.core.theme import COLORS


# Resumo do topo do painel direito: X/Y concluidas + MB/velocidade agregados
# (recebe tudo pronto de AppController.get_installation_summary).
class ProgressPanel(ctk.CTkFrame):
    def __init__(self, master) -> None:
        super().__init__(
            master,
            fg_color=COLORS["surface_alt"],
            corner_radius=8,
            border_width=1,
            border_color=COLORS["border"],
        )
        self.grid_columnconfigure(0, weight=1)

        title = ctk.CTkLabel(
            self,
            text="Estado de instalacao",
            font=ctk.CTkFont(size=16, weight="bold"),
            text_color=COLORS["text"],
        )
        title.grid(row=0, column=0, sticky="w", padx=14, pady=(14, 6))

        self.headline = ctk.CTkLabel(
            self,
            text="Sem instalacoes ativas",
            text_color=COLORS["muted"],
        )
        self.headline.grid(row=1, column=0, sticky="w", padx=14)

        self.progress = ctk.CTkProgressBar(
            self,
            height=8,
            progress_color=COLORS["accent"],
            fg_color=COLORS["surface_soft"],
        )
        self.progress.grid(row=2, column=0, sticky="ew", padx=14, pady=12)
        self.progress.set(0)

        self.summary = ctk.CTkLabel(
            self,
            text="0 ativas | 0 na fila",
            text_color=COLORS["muted"],
        )
        self.summary.grid(row=3, column=0, sticky="w", padx=14, pady=(0, 2))

        self.detail = ctk.CTkLabel(
            self,
            text="",
            text_color=COLORS["muted"],
            font=ctk.CTkFont(size=11),
        )
        self.detail.grid(row=4, column=0, sticky="w", padx=14, pady=(0, 14))
        self._last_signature: tuple | None = None

    def set_summary(self, payload: dict[str, float | int | str]) -> None:
        signature = (
            payload["headline"],
            payload["ratio"],
            payload["active"],
            payload["queued"],
            payload.get("detail", ""),
        )
        if signature == self._last_signature:
            return
        self._last_signature = signature

        self.headline.configure(text=str(payload["headline"]))
        self.progress.set(float(payload["ratio"]))
        self.summary.configure(
            text=f"{payload['active']} ativas | {payload['queued']} na fila"
        )
        self.detail.configure(text=str(payload.get("detail", "")))
