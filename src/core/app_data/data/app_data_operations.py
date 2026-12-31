import errno
import json
from collections import deque
from datetime import datetime
from pathlib import Path

from platformdirs import user_data_path
from textual import log

from shared.utils import save_file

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
    def read_data_from_json(cls, with_missing_vaults: bool = False) -> AppData:
        """The saved app data. What is missing or broken gets its default value.

        The recent vaults that are not there now can be in a disconnected drive.
        """

        try:
            with open(APP_DATA_FILE, "r", encoding="utf-8") as file:
                raw_data = json.load(file)
        except (OSError, ValueError, RecursionError):
            log.error("Failed to read app_data.json")
            return AppData()

        if not isinstance(raw_data, dict):
            return AppData()

        return AppData(
            preferences=cls._preferences_from_dict(raw_data.get("preferences")),
            recent_vaults=cls._recent_vaults_from_dicts(
                raw_data.get("recent_vaults"), with_missing_vaults
            ),
        )

    # These two read the file again: another window of the app can have changed it

    @classmethod
    def change_theme(cls, theme: ThemeName) -> None:
        app_data = cls.read_data_from_json(with_missing_vaults=True)
        app_data.preferences.theme = theme
        cls.save(app_data)

    @classmethod
    def add_recent_vault(cls, recent_vault: RecentVault) -> None:
        app_data = cls.read_data_from_json(with_missing_vaults=True)
        app_data.add_recent_vault(recent_vault)
        cls.save(app_data)

    @classmethod
    def save(cls, app_data: AppData) -> None:

        raw_data = {
            "preferences": {"theme": app_data.preferences.theme},
            "recent_vaults": cls._recent_vaults_to_dicts(app_data.recent_vaults),
        }

        APP_DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
        save_file(APP_DATA_FILE, json.dumps(raw_data, indent=2).encode())

    @classmethod
    def vault_exists(cls, vault_path: Path) -> bool:
        try:
            return vault_path.is_file()
        except OSError as error:
            # No permission or no network: it can not be checked, so keep it in the list
            return error.errno != errno.ENAMETOOLONG

    @classmethod
    def _preferences_from_dict(cls, raw_preferences: object) -> Preferences:
        try:
            return Preferences(theme=ThemeName(raw_preferences["theme"]))  # pyright: ignore[reportIndexIssue]
        except (KeyError, TypeError, ValueError):
            return Preferences()

    @classmethod
    def _recent_vaults_from_dicts(
        cls, raw_recent_vaults: object, with_missing: bool
    ) -> deque[RecentVault]:
        recent_vaults = deque(maxlen=MAX_RECENT_VAULTS)

        if not isinstance(raw_recent_vaults, list):
            return recent_vaults

        for raw_recent_vault in raw_recent_vaults[:MAX_RECENT_VAULTS]:
            try:
                recent_vault = cls._recent_vault_from_dict(raw_recent_vault)
            except (KeyError, TypeError, ValueError):  # skip only the broken one
                continue

            if with_missing or cls.vault_exists(recent_vault.path):
                recent_vaults.append(recent_vault)

        return recent_vaults

    @classmethod
    def _recent_vaults_to_dicts(cls, recent_vaults: deque[RecentVault]) -> list[dict]:
        raw_recent_vaults = []

        for recent_vault in recent_vaults:
            raw_recent_vaults.append(cls._recent_vault_to_dict(recent_vault))

        return raw_recent_vaults

    @classmethod
    def _recent_vault_to_dict(cls, recent_vault: RecentVault) -> dict:
        return {
            "path": str(recent_vault.path.resolve()),
            "last_opened": cls._date_to_text(recent_vault.last_opened),
            "entries": recent_vault.entries,
        }

    @classmethod
    def _recent_vault_from_dict(cls, raw_recent_vault: dict) -> RecentVault:
        entries = raw_recent_vault["entries"]

        return RecentVault(
            path=Path(raw_recent_vault["path"]).resolve(),
            last_opened=cls._date_from_text(raw_recent_vault["last_opened"]),
            entries=entries if isinstance(entries, int) else 0,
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
