from pathlib import Path

from pydantic import BaseModel


class TranscriptSegment(BaseModel):
    start: float
    end: float
    text: str


class Transcript(BaseModel):
    recording_path: Path
    language: str
    duration_seconds: float
    text: str
    segments: list[TranscriptSegment]