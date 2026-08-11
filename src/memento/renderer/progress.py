from contextlib import contextmanager

from rich.console import Console
from rich.status import Status

console = Console()


@contextmanager
def progress(message: str):
    with console.status(message, spinner="dots") as status:
        yield status