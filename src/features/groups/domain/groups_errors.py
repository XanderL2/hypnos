class GroupNotFoundError(ValueError):
    """The group is not in the vault anymore."""


class DeleteGroupError(ValueError):
    """The group can't go to the recycle bin. The message says why."""
