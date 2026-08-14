from huggingface_hub import snapshot_download
from huggingface_hub.errors import LocalEntryNotFoundError
from parakeet_mlx import from_pretrained

from memento.config import settings
from memento.models import Recording, Transcript, TranscriptSegment


class Transcriber:
    def __init__(self) -> None:
        model_id = settings.transcription.model

        try:
            model_path = snapshot_download(
                model_id,
                local_files_only=True,
            )
        except LocalEntryNotFoundError:
            model_path = snapshot_download(
                model_id,
            )

        self.model = from_pretrained(model_path)

    def transcribe(
        self,
        recording: Recording,
    ) -> Transcript:
        result = self.model.transcribe(
            str(recording.file_path),
            chunk_duration=(
                settings.transcription.chunk_duration
            ),
            overlap_duration=(
                settings.transcription.overlap_duration
            ),
        )

        segments: list[TranscriptSegment] = []
        text_parts: list[str] = []

        for sentence in result.sentences:
            text = sentence.text.strip()

            if not text:
                continue

            segments.append(
                TranscriptSegment(
                    start=sentence.start,
                    end=sentence.end,
                    text=text,
                )
            )

            text_parts.append(text)

        return Transcript(
            recording_path=recording.file_path,
            language=(
                settings.transcription.language
                or "en"
            ),
            duration_seconds=recording.duration_seconds,
            text="\n".join(text_parts),
            segments=segments,
        )
