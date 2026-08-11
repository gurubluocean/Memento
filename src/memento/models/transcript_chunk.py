from pydantic import BaseModel


class TranscriptChunk(BaseModel):
    index: int
    start: float
    end: float
    text: str