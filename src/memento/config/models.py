from pathlib import Path

from pydantic import BaseModel


class AppConfig(BaseModel):
    name: str
    tagline: str


class RecordingConfig(BaseModel):
    directory: Path
    format: str

    input_device: str

    sample_rate: int
    channels: int

    keep_audio: bool
    retention_days: int


class TranscriptionConfig(BaseModel):
    model: str
    chunk_duration: float = 120.0
    overlap_duration: float = 15.0
    language: str | None = "en"
    output_directory: Path


class ChunkingConfig(BaseModel):
    target_tokens: int
    overlap_tokens: int


class LLMConfig(BaseModel):
    provider: str
    host: str

    model: str
    context_size: int

    temperature: float
    max_tokens: int


class StorageConfig(BaseModel):
    database: Path


class ReportConfig(BaseModel):
    markdown_dir: Path
    json_dir: Path


class Settings(BaseModel):
    app: AppConfig
    recording: RecordingConfig
    transcription: TranscriptionConfig
    chunking: ChunkingConfig
    llm: LLMConfig
    storage: StorageConfig
    reports: ReportConfig