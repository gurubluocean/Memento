from memento.models import MeetingResult

from .database import Database


class MeetingPersistenceService:
    def __init__(self) -> None:
        self.database = Database()

    def save(
        self,
        result: MeetingResult,
    ) -> None:
        meeting_id = result.recording.file_path.parent.name

        with self.database.connect() as connection:
            cursor = connection.cursor()

            connection.execute("BEGIN")

            try:
                cursor.execute(
                    """
                    DELETE FROM decisions
                    WHERE meeting_id = ?
                    """,
                    (meeting_id,),
                )

                cursor.execute(
                    """
                    DELETE FROM action_items
                    WHERE meeting_id = ?
                    """,
                    (meeting_id,),
                )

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
        *,
        report_path: str | None = None,
        report_json_path: str | None = None,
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
                report_json_path,
                status
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                meeting_dir.name,
                result.recording.started_at.isoformat(),
                result.recording.duration_seconds,
                result.transcript.language,
                str(meeting_dir),
                str(result.transcript_path),
                report_path,
                report_json_path,
                "PROCESSING",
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

    def save_summary(
        self,
        meeting_id: str,
        summary,
    ) -> None:
        with self.database.connect() as connection:
            connection.execute(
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
            connection.commit()

    def create_meeting(
        self,
        result: MeetingResult,
    ) -> None:
        meeting_dir = result.recording.file_path.parent

        with self.database.connect() as connection:
            connection.execute(
                """
                INSERT OR IGNORE INTO meetings (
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
                    None,
                    None,
                    None,
                ),
            )
            connection.commit()

    def update_report_paths(
        self,
        result: MeetingResult,
    ) -> None:
        meeting_id = result.recording.file_path.parent.name
        meeting_dir = result.recording.file_path.parent

        with self.database.connect() as connection:
            connection.execute(
                """
                UPDATE meetings
                SET report_path = ?,
                    report_json_path = ?
                WHERE id = ?
                """,
                (
                    str(meeting_dir / "report.md"),
                    str(result.json_report),
                    meeting_id,
                ),
            )
            connection.commit()

    def update_status(
        self,
        meeting_id: str,
        status: str,
    ) -> None:
        with self.database.connect() as connection:
            connection.execute(
                """
                UPDATE meetings
                SET status = ?
                WHERE id = ?
                """,
                (status, meeting_id),
            )
            connection.commit()

    def reset_processing_data(
        self,
        meeting_id: str,
    ) -> None:
        """Clear derived processing data before reprocessing a meeting."""
        with self.database.connect() as connection:
            connection.execute("BEGIN")

            try:
                connection.execute(
                    """
                    DELETE FROM decisions
                    WHERE meeting_id = ?
                    """,
                    (meeting_id,),
                )

                connection.execute(
                    """
                    DELETE FROM action_items
                    WHERE meeting_id = ?
                    """,
                    (meeting_id,),
                )

                connection.execute(
                    """
                    DELETE FROM summaries
                    WHERE meeting_id = ?
                    """,
                    (meeting_id,),
                )

                connection.execute(
                    """
                    UPDATE meetings
                    SET
                        report_path = NULL,
                        report_json_path = NULL,
                        status = 'PROCESSING'
                    WHERE id = ?
                    """,
                    (meeting_id,),
                )

                connection.commit()

            except Exception:
                connection.rollback()
                raise