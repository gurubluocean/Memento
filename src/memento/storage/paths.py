from pathlib import Path


class MeetingStorage:
    def __init__(
        self,
        base_dir: Path | str = "data/meetings",
    ) -> None:
        self.base_dir = Path(base_dir)
        self.base_dir.mkdir(
            parents=True,
            exist_ok=True,
        )

    def meeting_dir(
        self,
        meeting_id: str,
    ) -> Path:
        path = self.base_dir / meeting_id
        path.mkdir(
            parents=True,
            exist_ok=True,
        )
        return path

    def recording_path(
        self,
        meeting_id: str,
        extension: str = ".wav",
    ) -> Path:
        return (
            self.meeting_dir(meeting_id)
            / f"recording{extension}"
        )

    def transcript_path(
        self,
        meeting_id: str,
    ) -> Path:
        return (
            self.meeting_dir(meeting_id)
            / "transcript.txt"
        )

    def report_path(
        self,
        meeting_id: str,
        extension: str = ".md",
    ) -> Path:
        return (
            self.meeting_dir(meeting_id)
            / f"report{extension}"
        )