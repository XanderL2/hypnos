from copy import deepcopy
from typing import Any
from uuid import UUID

from pykeepass.group import Group as KpGroup
from pykeepass.pykeepass import PyKeePass

from features.entries import EntriesOperations

from ..domain.groups_entities import CreateGroup, Group, RenameGroup
from ..domain.groups_errors import GroupError, GroupNotFoundError


class GroupOperations:
    @classmethod
    def get_root_group(cls, kp: PyKeePass) -> Group:
        root = kp.root_group
        if not isinstance(root, KpGroup):
            raise TypeError("The vault has no root group")

        return cls.group_from_kp_group(root)

    @classmethod
    def create_new_group(cls, create_group_data: CreateGroup, kp: PyKeePass) -> Group:

        parent_group = cls._find_unique_kp_group(create_group_data.parent_group.id, kp)

        name = create_group_data.name

        new_kp_group: KpGroup = kp.add_group(parent_group, name)

        return cls.group_from_kp_group(new_kp_group)

    @classmethod
    def delete_group(cls, group: Group, kp: PyKeePass) -> None:
        """Deletes the group forever, without using the recycle bin."""
        kp.delete_group(cls.find_kp_group(group.id, kp))

    @classmethod
    def rename_group(cls, rename_group_data: RenameGroup, kp: PyKeePass) -> Group:

        new_name = rename_group_data.new_name
        group_id = rename_group_data.group.id

        kp_group = cls._find_unique_kp_group(group_id, kp)
        kp_group.name = new_name
        kp_group.touch(modify=True)

        return cls.group_from_kp_group(kp_group)

    @classmethod
    def copy_group(cls, group: Group, kp: PyKeePass) -> Any:
        """A copy of the group as it is in `kp`, to use it later in `restore_group`."""
        return deepcopy(cls.find_kp_group(group.id, kp)._element)

    @classmethod
    def restore_group(cls, group: Group, old_copy: Any, kp: PyKeePass) -> None:
        """Leave the group exactly as it was in the copy, also its dates."""
        element = cls.find_kp_group(group.id, kp)._element
        element.getparent().replace(element, old_copy)

    # ---- For the operations of other modules -----
    @staticmethod
    def find_kp_group(group_id: UUID, kp: PyKeePass) -> KpGroup:
        kp_group = kp.find_groups(uuid=group_id, first=True)

        if isinstance(kp_group, KpGroup):
            return kp_group

        raise GroupNotFoundError("This group doesn't exist anymore.")

    @classmethod
    def group_from_kp_group(cls, kp_group: KpGroup) -> Group:
        return Group(
            id=kp_group.uuid,
            name=kp_group.name or "",
            entries=EntriesOperations.get_entries_from_kp_groups(kp_group),
            sub_groups=[cls.group_from_kp_group(sub) for sub in kp_group.subgroups],
        )

    # ---- Private Methods -----
    @classmethod
    def _find_unique_kp_group(cls, group_id: UUID, kp: PyKeePass) -> KpGroup:
        """With a repeated id, the change could be made in the other one."""
        if len(kp.find_groups(uuid=group_id) or []) > 1:
            raise GroupError("Two groups of this vault have the same id.")
        return cls.find_kp_group(group_id, kp)
