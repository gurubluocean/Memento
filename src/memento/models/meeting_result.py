from pathlib import Path

from pydantic import BaseModel, Field

from .chunk_summary import ChunkSummary
from .extraction import ExtractionResult
from .recording import Recording
from .transcript import Transcript
from .transcript_chunk import TranscriptChunk


class MeetingResult(BaseModel):
    recording: Recording

    transcript: Transcript
    transcript_path: Path | None = None

    chunks: list[TranscriptChunk] = Field(default_factory=list)

    chunk_summaries: list[ChunkSummary] = Field(default_factory=list)

    extractions: list[ExtractionResult] = Field(default_factory=list)

    markdown_report: str | None = None
    json_report: Path | None = None