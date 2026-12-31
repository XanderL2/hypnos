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

        resolved_vault = RecentVault(
            path=new_recent_vault.path.resolve(),
            last_opened=new_recent_vault.last_opened,
            entries=new_recent_vault.entries,
        )

        self._remove_recent_vault(resolved_vault.path)
        self.recent_vaults.appendleft(resolved_vault)

    def _remove_recent_vault(self, path: Path) -> None:

        for vault in list(self.recent_vaults):  # a copy, to remove while looping
            if vault.path == path or self._is_same_file(vault.path, path):
                self.recent_vaults.remove(vault)

    @staticmethod
    def _is_same_file(one: Path, other: Path) -> bool:
        """Two texts can be the same file: the disk of a Mac ignores the case."""
        try:
            return one.samefile(other)
        except (OSError, ValueError):  # not there, or an impossible path
            return False
