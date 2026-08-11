import os
import shutil
from dataclasses import dataclass
from pathlib import Path

from memento.ollama import OllamaClient
from memento.storage import MeetingStorage


@dataclass(frozen=True)
class DoctorCheck:
    name: str
    ok: bool
    detail: str


class DoctorService:
    def __init__(self) -> None:
        self.storage = MeetingStorage()

    def run(self) -> list[DoctorCheck]:
        return [
            self._check_ffmpeg(),
            self._check_storage(),
            self._check_ollama(),
        ]

    def _check_ffmpeg(self) -> DoctorCheck:
        path = shutil.which("ffmpeg")

        if path is None:
            return DoctorCheck(
                name="FFmpeg",
                ok=False,
                detail="not found in PATH",
            )

        return DoctorCheck(
            name="FFmpeg",
            ok=True,
            detail=path,
        )

    def _check_storage(self) -> DoctorCheck:
        path = self.storage.base_dir

        if not path.exists():
            return DoctorCheck(
                name="Meeting storage",
                ok=False,
                detail=f"does not exist: {path}",
            )

        if not path.is_dir():
            return DoctorCheck(
                name="Meeting storage",
                ok=False,
                detail=f"not a directory: {path}",
            )

        if not os.access(path, os.W_OK):
            return DoctorCheck(
                name="Meeting storage",
                ok=False,
                detail=f"not writable: {path}",
            )

        return DoctorCheck(
            name="Meeting storage",
            ok=True,
            detail=str(path),
        )

    def _check_ollama(self) -> DoctorCheck:
        try:
            client = OllamaClient()
            client.list_models()
        except Exception as exc:
            return DoctorCheck(
                name="Ollama",
                ok=False,
                detail=str(exc),
            )

        return DoctorCheck(
            name="Ollama",
            ok=True,
            detail=f"{client.model} configured",
        )