from pathlib import Path

from memento.models import Recording
from memento.persistence import MeetingPersistenceService
from memento.pipeline.processor import MeetingProcessor
from memento.query import QueryService
from memento.storage import MeetingStorage


class MeetingReprocessingService:
    """Reprocess an existing meeting from its original recording."""

    def __init__(
        self,
        query: QueryService | None = None,
        storage: MeetingStorage | None = None,
        persistence: MeetingPersistenceService | None = None,
        processor: MeetingProcessor | None = None,
    ) -> None:
        self.query = query or QueryService()
        self.storage = storage or MeetingStorage()
        self.persistence = (
            persistence or MeetingPersistenceService()
        )
        self.processor = processor or MeetingProcessor()

    def reprocess(self, meeting_id: str) -> None:
        meeting_id = meeting_id.strip()

        if not meeting_id:
            raise ValueError(
                "Meeting ID cannot be empty."
            )

        meeting = self.query.get_meeting(meeting_id)

        if meeting is None:
            raise FileNotFoundError(
                f"Meeting not found: {meeting_id}"
            )

        recording_path = self.storage.recording_path(
            meeting_id,
        )

        if not recording_path.is_file():
            raise FileNotFoundError(
                f"Recording not found: {recording_path}"
            )

        recording = self._build_recording(
            meeting,
            recording_path,
        )

        # Do this only after the recording has been verified.
        self.persistence.reset_processing_data(
            meeting_id,
        )

        self.processor.process(recording)

    @staticmethod
    def _build_recording(
        meeting: dict,
        recording_path: Path,
    ) -> Recording:
        from datetime import datetime, timedelta

        try:
            created_at = datetime.fromisoformat(
                meeting["created_at"],
            )
        except (TypeError, ValueError) as exc:
            raise RuntimeError(
                "Invalid meeting creation timestamp: "
                f"{meeting['created_at']!r}"
            ) from exc

        duration_seconds = float(
            meeting["duration_seconds"] or 0.0
        )

        return Recording(
            file_path=recording_path,
            started_at=created_at,
            ended_at=(
                created_at
                + timedelta(seconds=duration_seconds)
            ),
            duration_seconds=duration_seconds,
            size_bytes=recording_path.stat().st_size,
        )