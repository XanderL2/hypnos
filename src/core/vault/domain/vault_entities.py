from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path

from features.groups import Group

DEFAULT_GROUPS = ("Personal", "Work", "Banks", "Servers")


class Encryption(Enum):
    CHA_CHA_20 = "chacha20"
    AES_256 = "aes256"
    TWOFISH = "twofish"


@dataclass
class Vault:
    """Represents a Vault entity"""

    path: Path
    name: str
    encryption: Encryption
    root: Group


@dataclass
class CreateVault:
    """Data required to create a new vault"""

    path: Path
    name: str
    password: str = field(repr=False)
    encryption: Encryption
    create_default_groups: bool


@dataclass
class UnlockVault:
    """Data required to unlock an existing vault."""

    path: str
    password: str = field(repr=False)
