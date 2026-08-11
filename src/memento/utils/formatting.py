def format_duration(seconds: float | int | None) -> str:
    """Format a duration as a compact human-readable string."""
    if seconds is None:
        return "-"

    seconds = max(0, float(seconds))

    if seconds < 0.001:
        return "<1ms"

    if seconds < 1:
        return f"{seconds * 1000:.0f}ms"

    total_seconds = int(round(seconds))
    hours, remainder = divmod(total_seconds, 3600)
    minutes, seconds = divmod(remainder, 60)

    if hours:
        parts = [f"{hours}h"]
        if minutes:
            parts.append(f"{minutes}m")
        if seconds:
            parts.append(f"{seconds}s")
        return " ".join(parts)

    if minutes:
        return f"{minutes}m {seconds}s"

    return f"{seconds}s"