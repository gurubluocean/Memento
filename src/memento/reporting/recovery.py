from __future__ import annotations

from datetime import datetime, timedelta
from pathlib import Path

from memento.extraction import ExtractionService
from memento.models import (
    ChunkSummary,
    ExtractionResult,
    MeetingResult,
    Recording,
    Transcript,
)
from memento.persistence import MeetingPersistenceService
from memento.query import QueryService
from memento.reporting.writer import ReportWriter
from memento.storage import MeetingStorage
from memento.synthesizer import SynthesizerService
from memento.renderer import progress
from memento.metadata import MetadataWriter


class ReportRecoveryService:
    """Recover or regenerate a meeting report."""

    def __init__(
        self,
        query: QueryService | None = None,
        storage: MeetingStorage | None = None,
        persistence: MeetingPersistenceService | None = None,
        extractor: ExtractionService | None = None,
        synthesizer: SynthesizerService | None = None,
        report_writer: ReportWriter | None = None,
    ) -> None:
        self.query = query or QueryService()
        self.storage = storage or MeetingStorage()
        self.persistence = (
            persistence or MeetingPersistenceService()
        )
        self.extractor = extractor or ExtractionService()
        self.synthesizer = (
            synthesizer or SynthesizerService()
        )
        self.report_writer = (
            report_writer or ReportWriter()
        )
        self.metadata_writer = MetadataWriter()

    def recover(
        self,
        meeting_id: str,
        *,
        force: bool = False,
    ) -> Path:
        """
        Generate a missing report or regenerate an existing report.

        A report that already exists is protected unless force=True.
        """
        meeting_id = meeting_id.strip()

        if not meeting_id:
            raise ValueError("Meeting ID cannot be empty.")

        with progress("Loading meeting..."):
            meeting = self.query.get_meeting(meeting_id)

        if meeting is None:
            raise FileNotFoundError(
                f"Meeting not found: {meeting_id}"
            )

        report_path = self.storage.report_path(meeting_id)

        if report_path.is_file() and not force:
            raise FileExistsError(
                "Report already exists. "
                "Use --force to regenerate it."
            )

        with progress("Loading persisted summaries..."):
            summaries = self._load_summaries(meeting)

        if not summaries:
            raise RuntimeError(
                "Cannot regenerate report: "
                "no persisted chunk summaries were found."
            )

        with progress("Extracting meeting details..."):
            extractions = self._extract_details(
                summaries,
            )

        with progress("Preparing report..."):
            result = self._build_meeting_result(
                meeting,
                meeting_id,
                summaries,
                extractions,
            )

        with progress("Generating report..."):
            report = self.synthesizer.synthesize(
                summaries,
                extractions,
            )

        if not report.markdown.strip():
            raise RuntimeError(
                "Report generation returned empty content."
            )

        result.markdown_report = report.markdown

        with progress("Saving report..."):
            markdown_path, json_path = (
                self.report_writer.write(result)
            )

            result.json_report = json_path

            self.persistence.update_report_paths(
                result,
            )

            self.persistence.save(
                result,
            )

            self.persistence.update_status(
                meeting_id,
                "COMPLETED",
            )
            self.metadata_writer.write(result)

        return markdown_path

    @staticmethod
    def _load_summaries(
        meeting: dict,
    ) -> list[ChunkSummary]:
        """Load persisted chunk summaries."""
        summaries: list[ChunkSummary] = []

        for row in meeting.get("summaries", []):
            summary = (row.get("summary") or "").strip()
            context = (row.get("context") or "").strip()

            if not summary and not context:
                continue

            summaries.append(
                ChunkSummary(
                    chunk_index=int(row["chunk_index"]),
                    summary=summary,
                    context=context,
                )
            )

        summaries.sort(
            key=lambda item: item.chunk_index,
        )

        return summaries

    def _extract_details(
        self,
        summaries: list[ChunkSummary],
    ) -> list[ExtractionResult]:
        """Re-run extraction from persisted summaries."""
        extractions: list[ExtractionResult] = []

        for summary in summaries:
            extraction = self.extractor.extract(
                summary.model_dump_json(
                    indent=2,
                )
            )
            extractions.append(extraction)

        return extractions

    def _build_meeting_result(
        self,
        meeting: dict,
        meeting_id: str,
        summaries: list[ChunkSummary],
        extractions: list[ExtractionResult],
    ) -> MeetingResult:
        """
        Reconstruct the MeetingResult required by ReportWriter.

        QueryService returns database dictionaries, so the actual
        Recording and Transcript models must be rebuilt here.
        """
        transcript_path = self._resolve_transcript_path(
            meeting,
            meeting_id,
        )

        if not transcript_path.is_file():
            raise FileNotFoundError(
                f"Transcript not found: {transcript_path}"
            )

        transcript_text = transcript_path.read_text(
            encoding="utf-8",
        )

        recording_path = self.storage.recording_path(
            meeting_id,
        )

        created_at = self._parse_created_at(
            meeting["created_at"],
        )

        duration_seconds = float(
            meeting["duration_seconds"] or 0.0
        )

        recording = Recording(
            file_path=recording_path,
            started_at=created_at,
            ended_at=(
                created_at
                + timedelta(
                    seconds=duration_seconds,
                )
            ),
            duration_seconds=duration_seconds,
            size_bytes=(
                recording_path.stat().st_size
                if recording_path.is_file()
                else 0
            ),
        )

        transcript = Transcript(
            recording_path=recording_path,
            language=meeting["language"] or "",
            duration_seconds=duration_seconds,
            text=transcript_text,
            segments=[],
        )

        return MeetingResult(
            recording=recording,
            transcript=transcript,
            transcript_path=transcript_path,
            chunks=[],
            chunk_summaries=summaries,
            extractions=extractions,
            markdown_report=None,
            json_report=None,
        )

    def _resolve_transcript_path(
        self,
        meeting: dict,
        meeting_id: str,
    ) -> Path:
        """Resolve the persisted transcript path."""
        transcript_path = meeting.get(
            "transcript_path"
        )

        if transcript_path:
            path = Path(transcript_path)

            if path.is_file():
                return path

        return self.storage.transcript_path(
            meeting_id,
        )

    @staticmethod
    def _parse_created_at(
        value: str,
    ) -> datetime:
        try:
            return datetime.fromisoformat(value)
        except (TypeError, ValueError) as exc:
            raise RuntimeError(
                f"Invalid meeting creation timestamp: {value!r}"
            ) from exc