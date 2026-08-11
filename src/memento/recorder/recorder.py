import subprocess
import time
from datetime import datetime
from pathlib import Path

from rich.console import Console
from rich.live import Live
from rich.text import Text

from memento.config import settings
from memento.models import Recording
from memento.storage import MeetingStorage

console = Console()


class Recorder:
    def __init__(self) -> None:
        self.recording_dir = Path(settings.recording.directory)
        self.recording_dir.mkdir(parents=True, exist_ok=True)
        self.storage = MeetingStorage()

    def create_recording_path(self) -> Path:
        timestamp = datetime.now().strftime(
            "%Y-%m-%d_%H-%M-%S"
        )

        meeting_id = f"meeting_{timestamp}"

        return self.storage.recording_path(
            meeting_id,
            extension=f".{settings.recording.format}",
        )

    def record(self) -> Recording:
        output = self.create_recording_path()
        started_at = datetime.now()

        process = subprocess.Popen(
            [
                "ffmpeg",
                "-y",
                "-f",
                "avfoundation",
                "-i",
                settings.recording.input_device,
                "-ac",
                str(settings.recording.channels),
                "-ar",
                str(settings.recording.sample_rate),
                str(output),
            ],
            stdin=subprocess.PIPE,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            text=False,
        )

        console.print("\n[bold cyan]Memento[/bold cyan]")
        console.print("[green]Meeting recorder started[/green]")
        console.print("[dim]Press Ctrl+C to stop recording.[/dim]\n")

        start = time.time()

        try:
            with Live(console=console, refresh_per_second=4) as live:
                while process.poll() is None:
                    elapsed = int(time.time() - start)

                    hours = elapsed // 3600
                    minutes = (elapsed % 3600) // 60
                    seconds = elapsed % 60

                    if hours:
                        timer = f"{hours:02}:{minutes:02}:{seconds:02}"
                    else:
                        timer = f"{minutes:02}:{seconds:02}"

                    live.update(
                        Text(
                            f"● Recording... {timer}",
                            style="bold red",
                        )
                    )

                    time.sleep(0.25)

        except KeyboardInterrupt:
            if process.stdin:
                process.stdin.write(b"q\n")
                process.stdin.flush()

            process.wait(timeout=10)

        ended_at = datetime.now()

        console.print("\n[green]Recording stopped[/green]")

        if not output.exists():
            raise RuntimeError("Recording file was not created.")

        size = output.stat().st_size
        if size <= 0:
            raise RuntimeError("Recording is empty.")

        return Recording(
            file_path=output,
            started_at=started_at,
            ended_at=ended_at,
            duration_seconds=(ended_at - started_at).total_seconds(),
            size_bytes=size,
        )