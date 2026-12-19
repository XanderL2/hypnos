from dataclasses import dataclass, field
from uuid import UUID

from features.entries import Entry


@dataclass
class Group:
    id: UUID
    name: str
    entries: list[Entry] = field(default_factory=list)
    sub_groups: list["Group"] = field(default_factory=list)
