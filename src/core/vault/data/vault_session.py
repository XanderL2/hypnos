from dataclasses import dataclass

from pykeepass.pykeepass import PyKeePass

from ..domain.vault_entities import Vault


@dataclass
class VaultSession:
    """Represents an active vault session"""

    # Copy of the data, to show it on the screens. Never edit it: create it again from `kp`.
    opened_vault: Vault

    # The open file, to change and save the data. Only the operations use it.
    kp: PyKeePass

    # Hash of the file when it was read or saved, to know if another program changed it.
    file_hash: str
