import unicodedata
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

    def has_sub_group(self, name: str, ignore: "Group | None" = None) -> bool:
        """If there is a group with that name directly inside this one. Ignores upper case.

        `ignore` is a group that does not count, like the one you are renaming.
        """
        return any(
            _same_form(group.name) == _same_form(name)
            for group in self.sub_groups
            if group is not ignore
        )


def _same_form(name: str) -> str:
    """Lower case, without spaces around, and with one way to write each letter: `é` can also be `e` + accent."""
    return unicodedata.normalize("NFC", name.strip().lower())


@dataclass
class CreateGroup:
    """Represents the data required to create a new group or subgroup"""

    name: str
    parent_group: Group


@dataclass
class RenameGroup:
    """Represents the data required to rename a group"""

    group: Group
    new_name: str
