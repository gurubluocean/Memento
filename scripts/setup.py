from __future__ import annotations

import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

import yaml
from rich.console import Console
from rich.panel import Panel
from rich.prompt import Prompt
from rich.table import Table

PROJECT_DIR = Path(__file__).resolve().parent.parent
CONFIG_FILE = PROJECT_DIR / "config" / "settings.yaml"

LOCAL_BIN = Path.home() / ".local" / "bin"
LAUNCHER = LOCAL_BIN / "memento"

DEFAULT_MODEL = "qwen3:4b-instruct"

console = Console()


def run(
    command: list[str],
    *,
    check: bool = True,
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        command,
        check=check,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )


def command_exists(name: str) -> bool:
    return shutil.which(name) is not None


def show_header() -> None:
    console.print()
    console.print(
        Panel.fit(
            "[bold cyan]MEMENTO[/bold cyan]\n"
            "[dim]Your private AI memory for conversations[/dim]",
            border_style="cyan",
            padding=(1, 4),
        )
    )
    console.print()


def ensure_ffmpeg() -> None:
    if command_exists("ffmpeg"):
        console.print("  [green]✓[/green] FFmpeg")
        return

    console.print("  [yellow]●[/yellow] Installing FFmpeg...")
    run(["brew", "install", "ffmpeg"])

    if not command_exists("ffmpeg"):
        raise RuntimeError("FFmpeg installation failed.")

    console.print("  [green]✓[/green] FFmpeg installed")


def ensure_ollama() -> None:
    if command_exists("ollama"):
        console.print("  [green]✓[/green] Ollama")
        return

    console.print("  [yellow]●[/yellow] Installing Ollama...")

    run(
        [
            "brew",
            "install",
            "--cask",
            "ollama",
        ]
    )

    if not command_exists("ollama"):
        raise RuntimeError("Ollama installation failed.")

    console.print("  [green]✓[/green] Ollama installed")


def ollama_running() -> bool:
    result = run(
        ["ollama", "list"],
        check=False,
    )
    return result.returncode == 0


def ensure_ollama_running() -> None:
    if ollama_running():
        console.print("  [green]✓[/green] Ollama is running")
        return

    console.print("  [yellow]●[/yellow] Starting Ollama...")

    subprocess.Popen(
        ["ollama", "serve"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    for _ in range(30):
        if ollama_running():
            console.print("  [green]✓[/green] Ollama started")
            return

        time.sleep(1)

    raise RuntimeError("Ollama could not be started.")


def load_config() -> dict:
    if not CONFIG_FILE.exists():
        raise RuntimeError(
            f"Configuration file not found:\n{CONFIG_FILE}"
        )

    with CONFIG_FILE.open(
        "r",
        encoding="utf-8",
    ) as file:
        data = yaml.safe_load(file) or {}

    if not isinstance(data, dict):
        raise RuntimeError("Invalid settings.yaml format.")

    return data


def get_current_model() -> str:
    config = load_config()

    llm = config.get("llm", {})

    if not isinstance(llm, dict):
        raise RuntimeError("Invalid llm configuration.")

    model = llm.get("model")

    if isinstance(model, str) and model.strip():
        return model.strip()

    return DEFAULT_MODEL


def select_model() -> str:
    current = get_current_model()

    console.print()
    console.print(
        Panel(
            "Choose the Ollama model Memento will use.\n"
            "Press Enter to keep the current model.",
            title="Ollama",
            border_style="blue",
        )
    )

    model = Prompt.ask(
        "Model",
        default=current,
    ).strip()

    return model or DEFAULT_MODEL


def save_model(model: str) -> None:
    config = load_config()

    llm = config.setdefault("llm", {})

    if not isinstance(llm, dict):
        raise RuntimeError("Invalid llm configuration.")

    llm["model"] = model

    with CONFIG_FILE.open(
        "w",
        encoding="utf-8",
    ) as file:
        yaml.safe_dump(
            config,
            file,
            default_flow_style=False,
            sort_keys=False,
        )


def installed_models() -> set[str]:
    result = run(
        ["ollama", "list"],
        check=False,
    )

    if result.returncode != 0:
        return set()

    models: set[str] = set()

    for line in result.stdout.splitlines()[1:]:
        parts = line.split()

        if parts:
            models.add(parts[0])

    return models


def ensure_model(model: str) -> None:
    if model in installed_models():
        console.print(
            f"  [green]✓[/green] Model available: "
            f"[bold]{model}[/bold]"
        )
        return

    console.print(
        f"  [yellow]●[/yellow] Pulling "
        f"[bold]{model}[/bold]..."
    )

    result = subprocess.run(
        ["ollama", "pull", model],
    )

    if result.returncode != 0:
        raise RuntimeError(
            f"Failed to pull Ollama model: {model}"
        )

    console.print(
        f"  [green]✓[/green] Model ready: "
        f"[bold]{model}[/bold]"
    )


def install_launcher() -> None:
    LOCAL_BIN.mkdir(
        parents=True,
        exist_ok=True,
    )

    launcher = (
        "#!/usr/bin/env bash\n"
        "set -euo pipefail\n\n"
        f'exec uv run --project "{PROJECT_DIR}" '
        'memento "$@"\n'
    )

    LAUNCHER.write_text(
        launcher,
        encoding="utf-8",
    )

    LAUNCHER.chmod(0o755)

    console.print(
        f"  [green]✓[/green] CLI installed: {LAUNCHER}"
    )


def ensure_path() -> bool:
    current_path = os.environ.get("PATH", "").split(":")

    if str(LOCAL_BIN) in current_path:
        return True

    zshrc = Path.home() / ".zshrc"
    export_line = 'export PATH="$HOME/.local/bin:$PATH"'

    existing = (
        zshrc.read_text(encoding="utf-8")
        if zshrc.exists()
        else ""
    )

    if export_line not in existing:
        with zshrc.open(
            "a",
            encoding="utf-8",
        ) as file:
            file.write(
                "\n# Memento\n"
                f"{export_line}\n"
            )

    return False


def show_summary(
    model: str,
    path_ready: bool,
) -> None:
    table = Table(
        title="Installation",
        border_style="cyan",
    )

    table.add_column("Component")
    table.add_column("Status")

    table.add_row("Project", str(PROJECT_DIR))
    table.add_row("Python", "3.12 (uv)")
    table.add_row(
        "Environment",
        str(PROJECT_DIR / ".venv"),
    )
    table.add_row("FFmpeg", "Ready")
    table.add_row("Ollama", "Ready")
    table.add_row("Model", model)
    table.add_row("CLI", str(LAUNCHER))

    console.print()
    console.print(table)

    if path_ready:
        message = (
            "[bold green]Memento is ready.[/bold green]\n\n"
            "[bold]Available commands:[/bold]\n"
            "  [cyan]memento[/cyan]                    Start a recording\n"
            "  [cyan]memento list[/cyan]               List meetings\n"
            "  [cyan]memento report --latest[/cyan]     Show latest report\n"
            "  [cyan]memento report <id>[/cyan]        Show a meeting report\n"
            "  [cyan]memento show <id>[/cyan]          Show meeting details\n"
            "  [cyan]memento search <query>[/cyan]     Search meetings\n"
            "  [cyan]memento tasks[/cyan]              Show open tasks\n"
            "  [cyan]memento --help[/cyan]             Show help"
        )
    else:
        message = (
            "[bold green]Memento is installed.[/bold green]\n\n"
            "Open a new terminal to load the CLI.\n\n"
            "[bold]Available commands:[/bold]\n"
            "  [cyan]memento[/cyan]                    Start a recording\n"
            "  [cyan]memento list[/cyan]               List meetings\n"
            "  [cyan]memento report --latest[/cyan]     Show latest report\n"
            "  [cyan]memento report <id>[/cyan]        Show a meeting report\n"
            "  [cyan]memento show <id>[/cyan]          Show meeting details\n"
            "  [cyan]memento search <query>[/cyan]     Search meetings\n"
            "  [cyan]memento tasks[/cyan]              Show open tasks\n"
            "  [cyan]memento --help[/cyan]             Show help"
        )

    console.print(
        Panel(
            message,
            title="Complete",
            border_style="green",
        )
    )


def main() -> None:
    show_header()

    try:
        ensure_ffmpeg()
        ensure_ollama()

        model = select_model()

        save_model(model)
        console.print(
            "  [green]✓[/green] Configuration updated"
        )

        ensure_ollama_running()
        ensure_model(model)

        install_launcher()

        path_ready = ensure_path()

        show_summary(
            model=model,
            path_ready=path_ready,
        )

    except KeyboardInterrupt:
        console.print()
        console.print(
            Panel(
                "[yellow]Setup cancelled.[/yellow]",
                title="Memento",
                border_style="yellow",
            )
        )
        sys.exit(130)

    except Exception as exc:
        console.print()
        console.print(
            Panel(
                f"[bold red]Setup failed[/bold red]\n\n{exc}",
                title="Error",
                border_style="red",
            )
        )
        sys.exit(1)


if __name__ == "__main__":
    main()