from memento.persistence import Database


class QueryService:
    def __init__(self) -> None:
        self.database = Database()

    def list_meetings(self) -> list[dict]:
        with self.database.connect() as connection:
            rows = connection.execute(
                """
                SELECT
                    id,
                    created_at,
                    duration_seconds,
                    language
                FROM meetings
                ORDER BY created_at DESC
                """
            ).fetchall()

        return [dict(row) for row in rows]


    def get_meeting(
        self,
        meeting_id: str,
    ) -> dict | None:
        with self.database.connect() as connection:
            meeting_row = connection.execute(
                """
                SELECT
                    id,
                    created_at,
                    duration_seconds,
                    language,
                    directory,
                    transcript_path,
                    report_path,
                    report_json_path
                FROM meetings
                WHERE id = ?
                """,
                (meeting_id,),
            ).fetchone()

            if meeting_row is None:
                return None

            summary_rows = connection.execute(
                """
                SELECT
                    chunk_index,
                    summary,
                    context
                FROM summaries
                WHERE meeting_id = ?
                ORDER BY chunk_index
                """,
                (meeting_id,),
            ).fetchall()

            decision_rows = connection.execute(
                """
                SELECT
                    decision
                FROM decisions
                WHERE meeting_id = ?
                ORDER BY id
                """,
                (meeting_id,),
            ).fetchall()

            action_item_rows = connection.execute(
                """
                SELECT
                    owner,
                    task,
                    deadline,
                    status
                FROM action_items
                WHERE meeting_id = ?
                ORDER BY id
                """,
                (meeting_id,),
            ).fetchall()

        meeting = dict(meeting_row)

        meeting["summaries"] = [
            dict(row)
            for row in summary_rows
        ]

        meeting["decisions"] = [
            dict(row)
            for row in decision_rows
        ]

        meeting["action_items"] = [
            dict(row)
            for row in action_item_rows
        ]

        return meeting


    def search(
        self,
        query: str,
    ) -> list[dict]:
        query = query.strip()

        if not query:
            return []

        search_term = f"%{query}%"

        with self.database.connect() as connection:
            rows = connection.execute(
                """
                SELECT
                    m.id AS meeting_id,
                    m.created_at,
                    s.summary AS content,
                    'summary' AS source
                FROM summaries s
                JOIN meetings m
                    ON m.id = s.meeting_id
                WHERE s.summary LIKE ?

                UNION ALL

                SELECT
                    m.id AS meeting_id,
                    m.created_at,
                    s.context AS content,
                    'context' AS source
                FROM summaries s
                JOIN meetings m
                    ON m.id = s.meeting_id
                WHERE s.context LIKE ?

                UNION ALL

                SELECT
                    m.id AS meeting_id,
                    m.created_at,
                    d.decision AS content,
                    'decision' AS source
                FROM decisions d
                JOIN meetings m
                    ON m.id = d.meeting_id
                WHERE d.decision LIKE ?

                UNION ALL

                SELECT
                    m.id AS meeting_id,
                    m.created_at,
                    a.task AS content,
                    'action_item' AS source
                FROM action_items a
                JOIN meetings m
                    ON m.id = a.meeting_id
                WHERE a.task LIKE ?

                UNION ALL

                SELECT
                    m.id AS meeting_id,
                    m.created_at,
                    a.owner AS content,
                    'owner' AS source
                FROM action_items a
                JOIN meetings m
                    ON m.id = a.meeting_id
                WHERE a.owner LIKE ?

                UNION ALL

                SELECT
                    m.id AS meeting_id,
                    m.created_at,
                    a.deadline AS content,
                    'deadline' AS source
                FROM action_items a
                JOIN meetings m
                    ON m.id = a.meeting_id
                WHERE a.deadline LIKE ?

                ORDER BY created_at DESC
                """,
                (
                    search_term,
                    search_term,
                    search_term,
                    search_term,
                    search_term,
                    search_term,
                ),
            ).fetchall()

        return [dict(row) for row in rows]


    def open_tasks(self) -> list[dict]:
        with self.database.connect() as connection:
            rows = connection.execute(
                """
                SELECT
                    a.id,
                    a.meeting_id,
                    a.owner,
                    a.task,
                    a.deadline,
                    a.status,
                    m.created_at
                FROM action_items a
                JOIN meetings m
                    ON m.id = a.meeting_id
                WHERE a.status = ?
                ORDER BY m.created_at DESC, a.id
                """,
                ("OPEN",),
            ).fetchall()

        return [dict(row) for row in rows]

    def latest_meeting(self) -> dict | None:
        with self.database.connect() as connection:
            row = connection.execute(
                """
                SELECT
                    id,
                    created_at,
                    duration_seconds,
                    language,
                    directory,
                    transcript_path,
                    report_path,
                    report_json_path
                FROM meetings
                ORDER BY created_at DESC
                LIMIT 1
                """
            ).fetchone()

        if row is None:
            return None

        return dict(row)