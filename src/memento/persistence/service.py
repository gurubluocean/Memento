from memento.models import MeetingResult

from .database import Database


class MeetingPersistenceService:
    def __init__(self) -> None:
        self.database = Database()

    def save(
        self,
        result: MeetingResult,
    ) -> None:
        with self.database.connect() as connection:
            cursor = connection.cursor()

            connection.execute("BEGIN")

            try:
                self._save_meeting(cursor, result)
                self._save_summaries(cursor, result)
                self._save_decisions(cursor, result)
                self._save_action_items(cursor, result)

                connection.commit()

            except Exception:
                connection.rollback()
                raise

    def _save_meeting(
        self,
        cursor,
        result: MeetingResult,
    ) -> None:
        meeting_dir = result.recording.file_path.parent

        cursor.execute(
            """
            INSERT INTO meetings (
                id,
                created_at,
                duration_seconds,
                language,
                directory,
                transcript_path,
                report_path,
                report_json_path
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                meeting_dir.name,
                result.recording.started_at.isoformat(),
                result.recording.duration_seconds,
                result.transcript.language,
                str(meeting_dir),
                str(result.transcript_path),
                str(meeting_dir / "report.md"),
                str(result.json_report),
            ),
        )

    def _save_summaries(
        self,
        cursor,
        result: MeetingResult,
    ) -> None:
        meeting_id = result.recording.file_path.parent.name

        for summary in result.chunk_summaries:
            cursor.execute(
                """
                INSERT INTO summaries (
                    meeting_id,
                    chunk_index,
                    summary,
                    context
                )
                VALUES (?, ?, ?, ?)
                """,
                (
                    meeting_id,
                    summary.chunk_index,
                    summary.summary,
                    summary.context,
                ),
            )

    def _save_decisions(
        self,
        cursor,
        result: MeetingResult,
    ) -> None:
        meeting_id = result.recording.file_path.parent.name

        for extraction in result.extractions:
            for decision in extraction.decisions:
                cursor.execute(
                    """
                    INSERT INTO decisions (
                        meeting_id,
                        decision
                    )
                    VALUES (?, ?)
                    """,
                    (
                        meeting_id,
                        decision.decision,
                    ),
                )

    def _save_action_items(
        self,
        cursor,
        result: MeetingResult,
    ) -> None:
        meeting_id = result.recording.file_path.parent.name

        for extraction in result.extractions:
            for item in extraction.action_items:
                cursor.execute(
                    """
                    INSERT INTO action_items (
                        meeting_id,
                        owner,
                        task,
                        deadline,
                        status
                    )
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (
                        meeting_id,
                        item.owner,
                        item.task,
                        item.deadline,
                        "OPEN",
                    ),
                )