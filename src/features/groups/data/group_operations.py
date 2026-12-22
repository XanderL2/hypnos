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

#     @staticmethod
#     def create_new_group(create_group_data: CreateGroup, kp: PyKeePass) -> None:
#
#
#
#         return
#
    @classmethod
    def _group_from_kp_group(cls, kp_group: KpGroup) -> Group:
        return Group(
            id=kp_group.uuid,
            name=kp_group.name or "",
            entries=EntriesOperations.get_entries_from_kp_groups(kp_group),
            sub_groups=[cls._group_from_kp_group(sub) for sub in kp_group.subgroups],
        )
