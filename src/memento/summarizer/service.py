import json

from pydantic import ValidationError

from memento.models import ChunkSummary, TranscriptChunk
from memento.ollama import OllamaClient
from memento.utils import PromptLoader


class SummarizerService:
    def __init__(self) -> None:
        self._client = OllamaClient()
        self._loader = PromptLoader()

    def summarize(self, chunk: TranscriptChunk) -> ChunkSummary:
        template = self._loader.load("chunk")

        prompt = template.format(
            transcript=chunk.text,
        )

        response = self._client.generate(prompt)

        try:
            data = json.loads(response)
        except json.JSONDecodeError as exc:
            raise RuntimeError(
                "LLM returned invalid summary JSON."
            ) from exc

        data["chunk_index"] = chunk.index

        try:
            return ChunkSummary.model_validate(data)
        except ValidationError as exc:
            raise RuntimeError(
                "LLM returned an invalid chunk summary."
            ) from exc