from pydantic import BaseModel, Field


class Decision(BaseModel):
    decision: str


class ActionItem(BaseModel):
    owner: str
    task: str
    deadline: str


class Risk(BaseModel):
    risk: str


class OpenQuestion(BaseModel):
    question: str


class ExtractionResult(BaseModel):
    decisions: list[Decision] = Field(default_factory=list)

    action_items: list[ActionItem] = Field(default_factory=list)

    owners: list[str] = Field(default_factory=list)

    deadlines: list[str] = Field(default_factory=list)

    risks: list[Risk] = Field(default_factory=list)

    open_questions: list[OpenQuestion] = Field(default_factory=list)