from pathlib import Path


class PromptLoader:
    def __init__(self, prompt_dir: Path | None = None) -> None:
        self._prompt_dir = prompt_dir or Path("config/prompts")

    def load(self, name: str) -> str:
        path = self._prompt_dir / f"{name}.md"

        if not path.exists():
            raise FileNotFoundError(f"Prompt not found: {path}")

        return path.read_text(encoding="utf-8")