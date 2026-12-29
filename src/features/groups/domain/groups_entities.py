import unicodedata
from dataclasses import dataclass, field, replace
from uuid import UUID

from features.entries import Entry
from shared.utils import DIRECTION_MARKS, has_control_characters, visible_text

MAX_NAME_LENGTH = 255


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

    def group_of(self, entry: Entry) -> "Group | None":
        """The group that has the entry directly inside: this one, or one at any level."""
        if any(other.id == entry.id for other in self.entries):
            return self
        for sub_group in self.sub_groups:
            group = sub_group.group_of(entry)
            if group is not None:
                return group
        return None

    def has_inside(self, other: "Group") -> bool:
        """If the other group is inside this one, at any level."""
        return any(
            group.id == other.id or group.has_inside(other) for group in self.sub_groups
        )

    def without(self, removed: "Group") -> "Group":
        """A copy of this group that doesn't have the other one, at any level."""
        sub_groups = [
            group.without(removed)
            for group in self.sub_groups
            if group.id != removed.id
        ]
        return replace(self, sub_groups=sub_groups)

    def has_sub_group(self, name: str, ignore: "Group | None" = None) -> bool:
        """If there is a group with that name directly inside this one. Ignores upper case.

        `ignore` is a group that does not count, like the one you are renaming.
        """
        return any(
            _same_form(group.name) == _same_form(name)
            for group in self.sub_groups
            if group is not ignore
        )


def is_valid_group_name(name: str) -> bool:
    """If a group can have this name. It has to be seen, and the vault has to be able to save it."""
    return (
        0 < len(name) <= MAX_NAME_LENGTH
        and visible_text(name) != ""
        and not has_control_characters(name)
        and not any(character in DIRECTION_MARKS for character in name)
    )


def _same_form(name: str) -> str:
    """Lower case, without spaces around or invisible characters, and with one way to write each letter: `é` can also be `e` + accent."""
    return unicodedata.normalize("NFC", visible_text(name).lower())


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
