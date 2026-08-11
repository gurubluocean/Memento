import json
from pathlib import Path

from memento.models import MeetingMetadata, MeetingResult


class MetadataWriter:
    def write(
        self,
        result: MeetingResult,
    ) -> Path:
        meeting_dir = result.recording.file_path.parent

        metadata_path = meeting_dir / "metadata.json"

        metadata = MeetingMetadata(
            meeting_id=meeting_dir.name,
            created_at=result.recording.started_at,
            duration_seconds=result.recording.duration_seconds,
            language=result.transcript.language,
            files={
                "recording": result.recording.file_path.name,
                "transcript": (
                    result.transcript_path.name
                    if result.transcript_path
                    else ""
                ),
                "report": (
                    result.markdown_report
                    and "report.md"
                    or ""
                ),
                "report_json": (
                    result.json_report.name
                    if result.json_report
                    else ""
                ),
            },
        )

        metadata_path.write_text(
            json.dumps(
                metadata.model_dump(mode="json"),
                indent=2,
            ),
            encoding="utf-8",
        )

        return metadata_path