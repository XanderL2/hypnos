class WrongPasswordError(Exception):
    """The master password does not open the vault."""


class DamagedVaultError(Exception):
    """The vault file can not be read."""


class VaultPermissionError(Exception):
    """The user has no permission to read the vault file."""
