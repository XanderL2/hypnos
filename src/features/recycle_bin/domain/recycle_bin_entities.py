from dataclasses import dataclass
from datetime import datetime

from features.entries import Entry
from features.groups import Group


@dataclass
class DeletedItem:
    """Represents a group or an entry that is in the recycle bin"""

    content: Group | Entry
    deleted_at: datetime | None = None  # with time zone. None if it is not known


@dataclass
class RestoreItem:
    """Represents the data required to take something out of the recycle bin"""

    item: DeletedItem
    parent_group: Group
