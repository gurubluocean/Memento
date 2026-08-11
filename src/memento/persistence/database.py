from pathlib import Path
import sqlite3


class Database:
    def __init__(
        self,
        db_path: Path | str = "data/memento.db",
    ) -> None:
        self.db_path = Path(db_path)

        self.db_path.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

    def connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.db_path)
        connection.row_factory = sqlite3.Row

        return connection