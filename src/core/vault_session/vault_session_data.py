from dataclasses import dataclass

from pykeepass.pykeepass import PyKeePass

from core.vault import Vault


@dataclass
class VaultSession:

    """Represents an active vault session"""

    opened_vault: Vault
    kp: PyKeePass
