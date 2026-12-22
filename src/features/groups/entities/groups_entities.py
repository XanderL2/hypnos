from dataclasses import dataclass, field
from uuid import UUID

from features.entries import Entry


@dataclass
class Group:

    """Represents a Group Entity"""

    id: UUID
    name: str
    entries: list[Entry] = field(default_factory=list)
    sub_groups: list["Group"] = field(default_factory=list)


@dataclass
class CreateGroup:
    """Represents the data required to create a new group or subgroup"""

    name: str
    parent_group: Group | None = None
