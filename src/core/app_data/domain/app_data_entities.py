from collections import deque
from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum
from pathlib import Path

MAX_RECENT_VAULTS = 5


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
    entries: int = None



@dataclass
class AppData:

    """What the app keeps between runs. Never secrets: the file is not encrypted."""

    preferences: Preferences = field(default_factory=Preferences)
    recent_vaults: deque[RecentVault] = field(
        default_factory = lambda: deque(maxlen=MAX_RECENT_VAULTS)
    )


    def append_new_recent_vault(self, new_recent_vault: RecentVault) -> None:

        has_space_for_new_vault =  len(self.recent_vaults) < MAX_RECENT_VAULTS;

        if not has_space_for_new_vault:
            self.recent_vaults.popleft(); 
            
        self.recent_vaults.append(new_recent_vault);
        
        