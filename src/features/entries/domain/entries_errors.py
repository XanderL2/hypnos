class EntryNotFoundError(ValueError):
    """The entry is not in the vault anymore."""


class EntryGroupError(ValueError):
    """The group chosen for the entry can't be used."""
