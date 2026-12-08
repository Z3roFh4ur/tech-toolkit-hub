# Converte bytes num texto legivel ("--" se desconhecido, ex: "4.2 MB").
def format_bytes(value: float | None) -> str:
    if value is None:
        return "--"
    size = float(value)
    for unit in ("B", "KB", "MB"):
        if size < 1024:
            return f"{size:.0f} {unit}" if unit == "B" else f"{size:.1f} {unit}"
        size /= 1024
    return f"{size:.1f} GB"


# "" se nao houver velocidade valida (0/None), para nao mostrar "0 B/s" enganador.
def format_speed(bps: float | None) -> str:
    if not bps or bps <= 0:
        return ""
    return f"{format_bytes(bps)}/s"


def describe_download_detail(
    downloaded: float | None, total: float | None, speed_bps: float | None
) -> str:
    """Texto tipo '4.2 MB / 18.5 MB · faltam 14.3 MB · 1.3 MB/s', usado na fila e no detalhe da ferramenta."""
    parts: list[str] = []
    if total:
        downloaded = downloaded or 0.0
        remaining = max(0.0, total - downloaded)
        parts.append(f"{format_bytes(downloaded)} / {format_bytes(total)}")
        parts.append(f"faltam {format_bytes(remaining)}")

    speed_text = format_speed(speed_bps)
    if speed_text:
        parts.append(speed_text)

    return " · ".join(parts)
