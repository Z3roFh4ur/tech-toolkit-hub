# Paleta base da app (usada por quase todos os widgets em app/ui).
COLORS = {
    "app_bg": "#101114",
    "sidebar_bg": "#15161a",
    "surface": "#1b1d22",
    "surface_alt": "#23262c",
    "surface_soft": "#2c3038",
    "surface_warm": "#2b2822",
    "border": "#343842",
    "text": "#f4f1ea",
    "muted": "#aaa59b",
    "subtle": "#777d87",
    "accent": "#55d6a7",
    "accent_alt": "#f2b84b",
    "info": "#6aa7ff",
    "success": "#43c97f",
    "warning": "#f2b84b",
    "danger": "#ef6b63",
    "selection": "#2f6f5e",
}

# Cor por InstallState.value - badges, barras de progresso, etc.
STATUS_COLORS = {
    "unknown": "#777d87",
    "available": "#777d87",
    "installed": "#43c97f",
    "update_available": "#f2b84b",
    "queued": "#6aa7ff",
    "installing": "#f2b84b",
    "success": "#43c97f",
    "failed": "#ef6b63",
    "unsupported": "#b082ff",
}

# Sigla curta mostrada quando nao ha icone PNG (sidebar, cartoes, etc).
CATEGORY_ICONS = {
    "Dashboard": "HUB",
    "Favoritos": "FAV",
    "Rede": "NET",
    "Cyberseguranca": "SEC",
    "Monitorizacao": "MON",
    "Administracao Windows": "WIN",
    "Desenvolvimento": "DEV",
    "Cloud": "CLD",
    "Bases de Dados": "DB",
    "Virtualizacao": "VM",
    "Utilitarios": "UTL",
    "Ferramentas Microsoft": "MS",
    "Suporte Remoto": "RMT",
    "Comunicacao": "COM",
}

# Cor de destaque por categoria (borda dos cartoes, etc).
CATEGORY_COLORS = {
    "Rede": "#6aa7ff",
    "Cyberseguranca": "#ef6b63",
    "Monitorizacao": "#f2b84b",
    "Administracao Windows": "#8f9bff",
    "Desenvolvimento": "#55d6a7",
    "Cloud": "#4fd0e0",
    "Bases de Dados": "#c98bf0",
    "Virtualizacao": "#f2946b",
    "Utilitarios": "#a3c95a",
    "Ferramentas Microsoft": "#6aa7ff",
    "Suporte Remoto": "#f0b3d9",
    "Comunicacao": "#5cc8ff",
}

# Cores dos botoes de acao (instalar/abrir/atualizar/remover) por tipo.
ACTION_COLORS = {
    "install": {"fg": COLORS["accent"], "hover": COLORS["accent_alt"], "text": "#08231d"},
    "open": {"fg": COLORS["surface_soft"], "hover": COLORS["info"], "text": COLORS["text"]},
    "update": {"fg": COLORS["surface_soft"], "hover": COLORS["warning"], "text": COLORS["text"]},
    "uninstall": {"fg": COLORS["surface_soft"], "hover": COLORS["danger"], "text": COLORS["text"]},
    "neutral": {"fg": COLORS["surface_soft"], "hover": COLORS["surface_alt"], "text": COLORS["text"]},
}
