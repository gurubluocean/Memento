from faster_whisper import WhisperModel

from memento.config import settings
from memento.models import Recording, Transcript, TranscriptSegment


class Transcriber:
    def __init__(self) -> None:
        self.model = WhisperModel(
            settings.transcription.model,
            compute_type=settings.transcription.compute_type,
        )

    def transcribe(self, recording: Recording) -> Transcript:
        segments, info = self.model.transcribe(
            str(recording.file_path),
            beam_size=settings.transcription.beam_size,
            vad_filter=settings.transcription.vad_filter,
            language=settings.transcription.language,
        )

        transcript_segments: list[TranscriptSegment] = []
        text_parts: list[str] = []

        for segment in segments:
            transcript_segments.append(
                TranscriptSegment(
                    start=segment.start,
                    end=segment.end,
                    text=segment.text.strip(),
                )
            )
            text_parts.append(segment.text.strip())

        return Transcript(
            recording_path=recording.file_path,
            language=info.language,
            duration_seconds=recording.duration_seconds,
            text="\n".join(text_parts),
            segments=transcript_segments,
        )