from dataclasses import dataclass
from enum import Enum
from pathlib import Path

from features.groups import Group


class ENCRYPTION(Enum):
    CHA_CHA_20 = "chacha20"
    AES_256 = "aes256"


@dataclass
class Vault:
    """Represents a Vault entity"""

    path: Path
    name: str
    encryption: ENCRYPTION
    root: Group


@dataclass
class CreateVault:
    """Data required to create a new vault"""

    path: Path
    name: str
    password: str
    encryption: ENCRYPTION


@dataclass
class UnlockVault:
    """Data required to unlock an existing vault."""

    path: str
    password: str
