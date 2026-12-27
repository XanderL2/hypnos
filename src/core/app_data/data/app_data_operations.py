import json
from collections import deque
from datetime import datetime
from pathlib import Path

from platformdirs import user_data_path
from textual import log

from ..domain.app_data_entities import (
    MAX_RECENT_VAULTS,
    AppData,
    Preferences,
    RecentVault,
    ThemeName,
)

APP_DATA_FILE = user_data_path("password_manager") / "app_data.json"


class AppDataOperations:
    """Reads and writes the app data file (JSON). It works with the data only, no UI."""

    @classmethod
    def read_data_from_json(cls) -> AppData:
        """The saved app data. If the file is missing or broken, saves and returns the default one."""

        try:
            with open(APP_DATA_FILE, "r", encoding="utf-8") as file:
                raw_data = json.load(file)

            preferences = Preferences(theme=ThemeName(raw_data["preferences"]["theme"]))

            return AppData(
                preferences=preferences,
                recent_vaults=cls._recent_vaults_from_dicts(
                    raw_data["recent_vaults"]
                ),
            )

        except (OSError, ValueError, KeyError, TypeError):
            log.error("Failed to read app_data.json")
            default_app_data = AppData()
            return default_app_data

    @classmethod
    def save(cls, app_data: AppData) -> None:

        raw_data = {
            "preferences": {"theme": app_data.preferences.theme},
            "recent_vaults": cls._recent_vaults_to_dicts(
                app_data.recent_vaults
            ),
        }

        APP_DATA_FILE.parent.mkdir(parents=True, exist_ok=True)

        with open(APP_DATA_FILE, "w", encoding="utf-8") as file:
            json.dump(raw_data, file, indent=2)

    @classmethod
    def vault_exists(cls, vault_path: Path) -> bool:
        try:
            return vault_path.is_file()
        except PermissionError:  # it can not be checked, so keep it in the list
            return True

    @classmethod
    def _recent_vaults_from_dicts(cls, raw_recent_vaults: list[dict]) -> deque[RecentVault]:

        recent_vaults = deque(maxlen=MAX_RECENT_VAULTS)

        for raw_recent_vault in raw_recent_vaults[:MAX_RECENT_VAULTS]:

            recent_vault = cls._recent_vault_from_dict(raw_recent_vault)

            if(cls.vault_exists(recent_vault.path)):
                recent_vaults.append(recent_vault)

        return recent_vaults

    @classmethod
    def _recent_vaults_to_dicts(cls, recent_vaults: deque[RecentVault]) -> list[dict]:
        raw_recent_vaults = []

        for recent_vault in recent_vaults:
            raw_recent_vaults.append(
                cls._recent_vault_to_dict(recent_vault)
            )

        return raw_recent_vaults

    @classmethod
    def _recent_vault_to_dict(cls, recent_vault: RecentVault) -> dict:
        return {
            "path": str(recent_vault.path),
            "last_opened": cls._date_to_text(recent_vault.last_opened),
            "entries": recent_vault.entries,
        }

    @classmethod
    def _recent_vault_from_dict(cls, raw_recent_vault: dict) -> RecentVault:
        return RecentVault(
            path=Path(raw_recent_vault["path"]),
            last_opened=cls._date_from_text(
                raw_recent_vault["last_opened"]
            ),
            entries=raw_recent_vault["entries"],
        )

    @staticmethod
    def _date_from_text(text: str | None) -> datetime | None:
        if text is None:
            return None
        return datetime.fromisoformat(text)

    @staticmethod
    def _date_to_text(date: datetime | None) -> str | None:
        if date is None:
            return None
        return date.isoformat()
