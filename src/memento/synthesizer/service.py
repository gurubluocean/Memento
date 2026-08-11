from memento.models import ChunkSummary, ExtractionResult, MeetingReport
from memento.ollama import OllamaClient
from memento.utils import PromptLoader


class SynthesizerService:
    def __init__(self) -> None:
        self._client = OllamaClient()
        self._loader = PromptLoader()

    def synthesize(
        self,
        summaries: list[ChunkSummary],
        extractions: list[ExtractionResult],
    ) -> MeetingReport:
        template = self._loader.load("synthesis")

        summary_text = "\n\n".join(
            f"Chunk {summary.chunk_index}\n\n{summary.summary}"
            for summary in summaries
        )

        extraction_text = "\n\n".join(
            extraction.model_dump_json(indent=2)
            for extraction in extractions
        )

        prompt = template.format(
            summaries=summary_text,
            extractions=extraction_text,
        )

        return MeetingReport(
            markdown=self._client.generate(prompt),
        )