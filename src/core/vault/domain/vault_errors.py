class WrongPasswordError(Exception):
    """The master password does not open the vault."""


class DamagedVaultError(Exception):
    """The vault file can not be read."""


class VaultChangedError(Exception):
    """Another program changed the vault file after it was opened."""


class VaultSaveError(OSError):
    """The vault could not be prepared to save it. The file did not change."""


class VaultPermissionError(Exception):
    """The user has no permission to read the vault file."""
