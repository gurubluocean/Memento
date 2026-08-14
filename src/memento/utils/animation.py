from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from threading import Event, Thread

from rich.console import Console
from rich.live import Live
from rich.text import Text


console = Console()

_SPINNER_FRAMES = (
    "⠋",
    "⠙",
    "⠹",
    "⠸",
    "⠼",
    "⠴",
    "⠦",
    "⠧",
    "⠇",
    "⠏",
)

_SHIMMER_STYLES = (
    "dim",
    "bold",
    "bold reverse",
    "bold",
    "dim",
)


def _render_status(
    message: str,
    frame: int,
) -> Text:
    """Render one single-line animated status."""
    spinner = _SPINNER_FRAMES[
        frame % len(_SPINNER_FRAMES)
    ]

    result = Text()
    result.append(f"{spinner} ")

    if not message:
        return result

    position = frame % len(message)

    for index, character in enumerate(message):
        distance = abs(index - position)

        if distance == 0:
            style = _SHIMMER_STYLES[2]
        elif distance == 1:
            style = _SHIMMER_STYLES[1]
        elif distance == 2:
            style = _SHIMMER_STYLES[0]
        else:
            style = None

        result.append(
            character,
            style=style,
        )

    return result


@contextmanager
def animated_status(
    message: str,
    *,
    interval: float = 0.10,
) -> Iterator[None]:
    """Display a stable one-line spinner + text shimmer."""
    stop_event = Event()

    with Live(
        _render_status(message, 0),
        console=console,
        refresh_per_second=10,
        transient=True,
        auto_refresh=False,
    ) as live:

        def animate() -> None:
            frame = 0

            while not stop_event.wait(interval):
                frame += 1

                live.update(
                    _render_status(message, frame),
                    refresh=True,
                )

        thread = Thread(
            target=animate,
            daemon=True,
        )

        thread.start()

        try:
            yield
        finally:
            stop_event.set()
            thread.join(timeout=1.0)