from memento.persistence import Database


class QueryService:
    def __init__(self) -> None:
        self.database = Database()

    def list_meetings(
        self,
        limit: int = 20,
        search: str | None = None,
    ) -> list[dict]:
        query = """
            SELECT
                m.id,
                m.created_at,
                m.duration_seconds,
                m.language,
                m.status,
                COUNT(s.id) AS chunk_count
            FROM meetings m
            LEFT JOIN summaries s
                ON s.meeting_id = m.id
        """

        parameters: list[object] = []

        if search:
            query += """
                WHERE m.id LIKE ?
            """
            parameters.append(f"%{search.strip()}%")

        query += """
            GROUP BY
                m.id,
                m.created_at,
                m.duration_seconds,
                m.language,
                m.status
            ORDER BY m.created_at DESC
            LIMIT ?
        """

        parameters.append(limit)

        with self.database.connect() as connection:
            rows = connection.execute(
                query,
                parameters,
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
                    report_json_path,
                    status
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
                ORDER BY chunk_index ASC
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

        meeting["chunk_count"] = len(summary_rows)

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


    def search(self, query: str) -> list[dict]:
        """Search meeting summaries, decisions, and action items."""
        query = query.strip()

        if not query:
            return []

        search_term = f"%{query}%"

        sql = """
            SELECT
                m.id AS meeting_id,
                m.created_at,
                s.chunk_index,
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
                s.chunk_index,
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
                NULL AS chunk_index,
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
                NULL AS chunk_index,
                a.task AS content,
                'action item' AS source
            FROM action_items a
            JOIN meetings m
                ON m.id = a.meeting_id
            WHERE a.task LIKE ?

            UNION ALL

            SELECT
                m.id AS meeting_id,
                m.created_at,
                NULL AS chunk_index,
                a.owner AS content,
                'owner' AS source
            FROM action_items a
            JOIN meetings m
                ON m.id = a.meeting_id
            WHERE a.owner LIKE ?

            ORDER BY created_at DESC
        """

        with self.database.connect() as connection:
            rows = connection.execute(
                sql,
                (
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
                ORDER BY
                    CASE
                        WHEN a.deadline IS NULL OR a.deadline = ''
                        THEN 1
                        ELSE 0
                    END,
                    a.deadline ASC,
                    m.created_at DESC,
                    a.id
                """,
                ("OPEN",),
            ).fetchall()

        return [dict(row) for row in rows]

    def latest_meeting(self) -> dict | None:
        with self.database.connect() as connection:
            row = connection.execute(
                """
                SELECT id
                FROM meetings
                ORDER BY created_at DESC
                LIMIT 1
                """
            ).fetchone()

        if row is None:
            return None

        return self.get_meeting(row["id"])

    def list_tasks(
        self,
        status: str | None = None,
        owner: str | None = None,
    ) -> list[dict]:
        query = """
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
        """

        conditions = []
        parameters: list[str] = []

        if status:
            conditions.append("UPPER(a.status) = UPPER(?)")
            parameters.append(status.strip())

        if owner:
            conditions.append("LOWER(a.owner) LIKE LOWER(?)")
            parameters.append(f"%{owner.strip()}%")

        if conditions:
            query += " WHERE " + " AND ".join(conditions)

        query += """
            ORDER BY
                CASE
                    WHEN a.deadline IS NULL OR a.deadline = ''
                    THEN 1
                    ELSE 0
                END,
                a.deadline ASC,
                m.created_at DESC,
                a.id ASC
        """

        with self.database.connect() as connection:
            rows = connection.execute(
                query,
                parameters,
            ).fetchall()

        return [dict(row) for row in rows]

    def search_for_ask(
        self,
        category: str,
        queries: list[str],
    ) -> list[dict]:
        """Retrieve meeting information for the natural-language ask flow."""
        allowed_categories = {
            "decisions",
            "action_items",
            "summaries",
            "search",
        }

        if category not in allowed_categories:
            raise ValueError(
                f"Unsupported ask category: {category!r}"
            )

        cleaned_queries = list(
            dict.fromkeys(
                query.strip()
                for query in queries
                if isinstance(query, str) and query.strip()
            )
        )

        with self.database.connect() as connection:
            if category == "decisions":
                rows = connection.execute(
                    """
                    SELECT
                        m.id AS meeting_id,
                        m.created_at,
                        NULL AS chunk_index,
                        d.decision AS content,
                        'decision' AS source
                    FROM decisions d
                    JOIN meetings m
                        ON m.id = d.meeting_id
                    ORDER BY
                        m.created_at DESC,
                        d.id
                    """
                ).fetchall()

            elif category == "action_items":
                rows = connection.execute(
                    """
                    SELECT
                        m.id AS meeting_id,
                        m.created_at,
                        NULL AS chunk_index,
                        a.task AS content,
                        'action item' AS source
                    FROM action_items a
                    JOIN meetings m
                        ON m.id = a.meeting_id
                    ORDER BY
                        m.created_at DESC,
                        a.id
                    """
                ).fetchall()

            elif category == "summaries":
                rows = connection.execute(
                    """
                    SELECT
                        m.id AS meeting_id,
                        m.created_at,
                        s.chunk_index,
                        s.summary AS content,
                        'summary' AS source
                    FROM summaries s
                    JOIN meetings m
                        ON m.id = s.meeting_id

                    UNION ALL

                    SELECT
                        m.id AS meeting_id,
                        m.created_at,
                        s.chunk_index,
                        s.context AS content,
                        'context' AS source
                    FROM summaries s
                    JOIN meetings m
                        ON m.id = s.meeting_id

                    ORDER BY
                        created_at DESC,
                        chunk_index ASC
                    """
                ).fetchall()

            else:
                if not cleaned_queries:
                    return []

                conditions: list[str] = []
                parameters: list[str] = []

                for query in cleaned_queries:
                    search_term = f"%{query}%"

                    conditions.append(
                        """
                        (
                            s.summary LIKE ?
                            OR s.context LIKE ?
                            OR d.decision LIKE ?
                            OR a.task LIKE ?
                            OR a.owner LIKE ?
                        )
                        """
                    )

                    parameters.extend(
                        [
                            search_term,
                            search_term,
                            search_term,
                            search_term,
                            search_term,
                        ]
                    )

                rows = connection.execute(
                    f"""
                    SELECT
                        m.id AS meeting_id,
                        m.created_at,
                        s.chunk_index,
                        s.summary AS content,
                        'summary' AS source
                    FROM summaries s
                    JOIN meetings m
                        ON m.id = s.meeting_id
                    LEFT JOIN decisions d
                        ON d.meeting_id = m.id
                    LEFT JOIN action_items a
                        ON a.meeting_id = m.id
                    WHERE {" OR ".join(conditions)}

                    UNION

                    SELECT
                        m.id AS meeting_id,
                        m.created_at,
                        s.chunk_index,
                        s.context AS content,
                        'context' AS source
                    FROM summaries s
                    JOIN meetings m
                        ON m.id = s.meeting_id
                    LEFT JOIN decisions d
                        ON d.meeting_id = m.id
                    LEFT JOIN action_items a
                        ON a.meeting_id = m.id
                    WHERE {" OR ".join(conditions)}

                    UNION

                    SELECT
                        m.id AS meeting_id,
                        m.created_at,
                        NULL AS chunk_index,
                        d.decision AS content,
                        'decision' AS source
                    FROM decisions d
                    JOIN meetings m
                        ON m.id = d.meeting_id
                    LEFT JOIN summaries s
                        ON s.meeting_id = m.id
                    LEFT JOIN action_items a
                        ON a.meeting_id = m.id
                    WHERE {" OR ".join(conditions)}

                    UNION

                    SELECT
                        m.id AS meeting_id,
                        m.created_at,
                        NULL AS chunk_index,
                        a.task AS content,
                        'action item' AS source
                    FROM action_items a
                    JOIN meetings m
                        ON m.id = a.meeting_id
                    LEFT JOIN summaries s
                        ON s.meeting_id = m.id
                    LEFT JOIN decisions d
                        ON d.meeting_id = m.id
                    WHERE {" OR ".join(conditions)}

                    UNION

                    SELECT
                        m.id AS meeting_id,
                        m.created_at,
                        NULL AS chunk_index,
                        a.owner AS content,
                        'owner' AS source
                    FROM action_items a
                    JOIN meetings m
                        ON m.id = a.meeting_id
                    LEFT JOIN summaries s
                        ON s.meeting_id = m.id
                    LEFT JOIN decisions d
                        ON d.meeting_id = m.id
                    WHERE {" OR ".join(conditions)}

                    ORDER BY created_at DESC
                    """,
                    parameters * 5,
                ).fetchall()

        return [dict(row) for row in rows]