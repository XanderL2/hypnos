from uuid import UUID

from pykeepass.group import Group as KpGroup
from pykeepass.pykeepass import PyKeePass

from features.entries import EntriesOperations

from ..entities.groups_entities import CreateGroup, Group


class GroupOperations:
    @classmethod
    def get_root_group(cls, kp: PyKeePass) -> Group:
        root = kp.root_group
        if not isinstance(root, KpGroup):
            raise TypeError("The vault has no root group")

        return cls._group_from_kp_group(root)

    @classmethod
    def create_new_group(cls, create_group_data: CreateGroup, kp: PyKeePass) -> Group:

        parent_group = cls._find_kp_group(
            group_id=create_group_data.parent_group.id,
            kp=kp
        )

        name = create_group_data.name

        new_kp_group: KpGroup = kp.add_group(parent_group, name)

        return cls._group_from_kp_group(new_kp_group)

    @classmethod
    def delete_group(cls, group: Group, kp: PyKeePass) -> None:
        """Deletes the group forever, without using the recycle bin."""
        kp.delete_group(cls._find_kp_group(group.id, kp))





    # ---- Private Methods -----
    @staticmethod
    def _find_kp_group(group_id: UUID, kp: PyKeePass) -> KpGroup:
        kp_group = kp.find_groups(uuid=group_id, first=True)

        if  isinstance(kp_group, KpGroup):
            return kp_group

        raise ValueError("The group doesn't exist in the vault")

    @classmethod
    def _group_from_kp_group(cls, kp_group: KpGroup) -> Group:
        return Group(
            id=kp_group.uuid,
            name=kp_group.name or "",
            entries=EntriesOperations.get_entries_from_kp_groups(kp_group),
            sub_groups=[cls._group_from_kp_group(sub) for sub in kp_group.subgroups],
        )
