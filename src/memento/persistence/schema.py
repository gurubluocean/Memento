from memento.persistence.database import Database


class SchemaManager:
    def __init__(self) -> None:
        self.database = Database()

    def create(self) -> None:
        with self.database.connect() as connection:
            cursor = connection.cursor()

            cursor.executescript(
                """
                CREATE TABLE IF NOT EXISTS meetings (
                    id TEXT PRIMARY KEY,

                    created_at TEXT NOT NULL,
                    duration_seconds REAL NOT NULL,
                    language TEXT,

                    directory TEXT NOT NULL,

                    transcript_path TEXT,
                    report_path TEXT,
                    report_json_path TEXT,
                    status TEXT NOT NULL DEFAULT 'PROCESSING'
                );

                CREATE TABLE IF NOT EXISTS summaries (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,

                    meeting_id TEXT NOT NULL,

                    chunk_index INTEGER NOT NULL,

                    summary TEXT NOT NULL,
                    context TEXT,

                    UNIQUE (meeting_id, chunk_index),
                    FOREIGN KEY(meeting_id)
                        REFERENCES meetings(id)
                        ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS decisions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,

                    meeting_id TEXT NOT NULL,

                    decision TEXT NOT NULL,

                    FOREIGN KEY(meeting_id)
                        REFERENCES meetings(id)
                        ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS action_items (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,

                    meeting_id TEXT NOT NULL,

                    owner TEXT,
                    task TEXT NOT NULL,
                    deadline TEXT,
                    status TEXT NOT NULL DEFAULT 'OPEN',

                    FOREIGN KEY(meeting_id)
                        REFERENCES meetings(id)
                        ON DELETE CASCADE
                );
                """
            )

            connection.commit()