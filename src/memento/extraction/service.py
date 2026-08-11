import json

from pydantic import ValidationError

from memento.models import ExtractionResult
from memento.ollama import OllamaClient
from memento.utils import PromptLoader


class ExtractionService:
    def __init__(self) -> None:
        self._client = OllamaClient()
        self._loader = PromptLoader()

    def extract(self, meeting_summary: str) -> ExtractionResult:
        template = self._loader.load("extract")

        prompt = template.format(
            meeting=meeting_summary,
        )

        response = self._client.generate(prompt)

        try:
            data = json.loads(response)
        except json.JSONDecodeError as exc:
            raise RuntimeError("LLM returned invalid JSON.") from exc

        try:
            return ExtractionResult.model_validate(data)
        except ValidationError as exc:
            raise RuntimeError(
                "LLM returned an invalid extraction result."
            ) from exc