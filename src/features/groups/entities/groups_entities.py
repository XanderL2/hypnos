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

    def all_entries(self) -> list[Entry]:
        """Entries of this group and of all the groups inside it."""
        entries = list(self.entries)
        for sub_group in self.sub_groups:
            entries.extend(sub_group.all_entries())
        return entries


@dataclass
class CreateGroup:
    """Represents the data required to create a new group or subgroup"""

    name: str
    parent_group: Group
