import customtkinter as ctk

from app.core.theme import COLORS


# Popup Sim/Nao generico e bloqueante - usar sempre via ConfirmDialog.ask(...).
class ConfirmDialog(ctk.CTkToplevel):
    def __init__(
        self,
        master,
        title: str,
        message: str,
        confirm_text: str = "Confirmar",
        danger: bool = False,
    ) -> None:
        super().__init__(master)
        self.result = False

        self.title(title)
        self.geometry("420x210")
        self.resizable(False, False)
        self.configure(fg_color=COLORS["surface"])
        self.transient(master)
        self.grab_set()
        self.protocol("WM_DELETE_WINDOW", self._on_cancel)

        self.grid_columnconfigure(0, weight=1)

        heading = ctk.CTkLabel(
            self,
            text=title,
            font=ctk.CTkFont(size=17, weight="bold"),
            text_color=COLORS["text"],
            anchor="w",
        )
        heading.grid(row=0, column=0, sticky="ew", padx=24, pady=(24, 8))

        body = ctk.CTkLabel(
            self,
            text=message,
            wraplength=370,
            justify="left",
            anchor="w",
            text_color=COLORS["muted"],
            font=ctk.CTkFont(size=13),
        )
        body.grid(row=1, column=0, sticky="ew", padx=24, pady=(0, 20))

        button_row = ctk.CTkFrame(self, fg_color="transparent")
        button_row.grid(row=2, column=0, pady=(0, 22))

        cancel_button = ctk.CTkButton(
            button_row,
            text="Cancelar",
            width=110,
            height=36,
            corner_radius=8,
            fg_color=COLORS["surface_soft"],
            hover_color=COLORS["surface_alt"],
            text_color=COLORS["text"],
            command=self._on_cancel,
        )
        cancel_button.grid(row=0, column=0, padx=(0, 10))

        confirm_button = ctk.CTkButton(
            button_row,
            text=confirm_text,
            width=150,
            height=36,
            corner_radius=8,
            fg_color=COLORS["danger"] if danger else COLORS["accent"],
            hover_color="#c65850" if danger else COLORS["accent_alt"],
            text_color="#1a0a08" if danger else "#08231d",
            command=self._on_confirm,
        )
        confirm_button.grid(row=0, column=1)

        self.after(10, self._center_on_master)

    def _center_on_master(self) -> None:
        self.update_idletasks()
        master = self.master
        x = master.winfo_rootx() + max(0, (master.winfo_width() - self.winfo_width()) // 2)
        y = master.winfo_rooty() + max(0, (master.winfo_height() - self.winfo_height()) // 2)
        self.geometry(f"+{x}+{y}")

    def _on_confirm(self) -> None:
        self.result = True
        self.destroy()

    def _on_cancel(self) -> None:
        self.result = False
        self.destroy()

    # Abre o dialogo e so devolve quando o utilizador responder (True = confirmou).
    @classmethod
    def ask(
        cls,
        master,
        title: str,
        message: str,
        confirm_text: str = "Confirmar",
        danger: bool = False,
    ) -> bool:
        dialog = cls(master, title=title, message=message, confirm_text=confirm_text, danger=danger)
        master.wait_window(dialog)
        return dialog.result
