from pathlib import Path

from memento.models import Transcript


class TranscriptWriter:
    def save(
        self,
        transcript: Transcript,
    ) -> Path:
        output_file = (
            transcript.recording_path.parent
            / "transcript.txt"
        )

        output_file.write_text(
            transcript.text,
            encoding="utf-8",
        )

        return output_file