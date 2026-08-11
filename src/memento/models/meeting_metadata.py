from datetime import datetime
from pathlib import Path

from pydantic import BaseModel


class MeetingMetadata(BaseModel):
    meeting_id: str

    created_at: datetime

    duration_seconds: float

    language: str | None = None

    files: dict[str, str]