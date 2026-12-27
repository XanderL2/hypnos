class WrongPasswordError(Exception):
    """The master password does not open the vault."""


class DamagedVaultError(Exception):
    """The vault file can not be read."""
