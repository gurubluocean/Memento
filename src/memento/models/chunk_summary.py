from pydantic import BaseModel, Field


class ChunkSummary(BaseModel):
    chunk_index: int

    summary: str

    key_points: list[str] = Field(default_factory=list)
    decisions: list[str] = Field(default_factory=list)
    action_items: list[str] = Field(default_factory=list)
    open_questions: list[str] = Field(default_factory=list)

    context: str = ""