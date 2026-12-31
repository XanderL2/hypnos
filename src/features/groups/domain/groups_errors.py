class GroupError(ValueError):
    """The group can't be used. Its text is for the user."""


class GroupNotFoundError(GroupError):
    """The group is not in the vault anymore."""
