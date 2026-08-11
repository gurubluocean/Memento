import json
from pathlib import Path

from memento.models import MeetingResult


class ReportWriter:
    def write(
        self,
        result: MeetingResult,
    ) -> tuple[Path, Path]:
        meeting_dir = result.recording.file_path.parent

        markdown_path = meeting_dir / "report.md"
        json_path = meeting_dir / "report.json"

        self._write_markdown(
            markdown_path,
            result,
        )

        self._write_json(
            json_path,
            result,
        )

        return markdown_path, json_path

    def _write_markdown(
        self,
        path: Path,
        result: MeetingResult,
    ) -> None:
        if not result.markdown_report:
            raise RuntimeError(
                "Meeting report markdown is empty."
            )

        path.write_text(
            result.markdown_report,
            encoding="utf-8",
        )

    def _write_json(
        self,
        path: Path,
        result: MeetingResult,
    ) -> None:
        path.write_text(
            json.dumps(
                result.model_dump(mode="json"),
                indent=2,
            ),
            encoding="utf-8",
        )