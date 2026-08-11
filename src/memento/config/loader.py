from pathlib import Path

import yaml

from memento.config.models import Settings

CONFIG_FILE = Path("config/settings.yaml")


def load_settings() -> Settings:
    with CONFIG_FILE.open("r", encoding="utf-8") as f:
        return Settings.model_validate(yaml.safe_load(f))