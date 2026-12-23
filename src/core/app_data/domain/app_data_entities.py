from collections import deque
from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum
from pathlib import Path

MAX_RECENT_VAULTS = 4


class ThemeName(StrEnum):
    HUSH = "hush"
    NORD = "nord"
    DRACULA = "dracula"
    HUSH_LIGHT = "hush-light"


@dataclass
class Preferences:
    theme: ThemeName = ThemeName.HUSH


@dataclass
class RecentVault:
    path: Path
    last_opened: datetime | None = None
    entries: int = 0


@dataclass
class AppData:
    """What the app keeps between runs. Never secrets: the file is not encrypted."""

    preferences: Preferences = field(default_factory=Preferences)
    recent_vaults: deque[RecentVault] = field(
        default_factory=lambda: deque(maxlen=MAX_RECENT_VAULTS)
    )

    def add_recent_vault(self, new_recent_vault: RecentVault) -> None:
        """Puts the vault first in the list, without repeating it."""

        self._remove_recent_vault(new_recent_vault.path)
        self.recent_vaults.appendleft(new_recent_vault)

    def _remove_recent_vault(self, path: Path) -> None:

        for vault in list(self.recent_vaults):  # a copy, to remove while looping
            if vault.path == path:
                self.recent_vaults.remove(vault)
