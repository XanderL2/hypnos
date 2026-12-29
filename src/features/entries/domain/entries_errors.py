class EntryNotFoundError(ValueError):
    """The entry is not in the vault anymore."""


class EntryError(ValueError):
    """The entry, or the group chosen for it, can't be used."""
