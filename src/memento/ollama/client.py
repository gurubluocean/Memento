from ollama import Client

from memento.config import settings


class OllamaClient:
    def __init__(self) -> None:
        self._client = Client(host=settings.llm.host)
        self._model = settings.llm.model

    @property
    def model(self) -> str:
        return self._model

    def list_models(self) -> list[str]:
        response = self._client.list()

        models: list[str] = []
        for model in response.models:
            models.append(model.model)

        return models

    def generate(self, prompt: str) -> str:
        response = self._client.generate(
            model=self._model,
            prompt=prompt,
            options={
                "temperature": settings.llm.temperature,
                "num_ctx": settings.llm.context_size,
                "num_predict": settings.llm.max_tokens,
            },
        )

        return response.response