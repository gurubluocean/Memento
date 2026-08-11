from datetime import datetime
from pathlib import Path

from pydantic import BaseModel


class Recording(BaseModel):
    file_path: Path
    started_at: datetime
    ended_at: datetime

    duration_seconds: float
    size_bytes: int

    sample_rate: int | None = None
    channels: int | None = None
    sha256: str | None = None