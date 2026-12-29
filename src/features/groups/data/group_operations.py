from copy import deepcopy
from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from pykeepass.group import Group as KpGroup
from pykeepass.pykeepass import PyKeePass

from features.entries import EntriesOperations

from ..domain.groups_entities import CreateGroup, Group, RenameGroup
from ..domain.groups_errors import DeleteGroupError, GroupNotFoundError


class GroupOperations:
    @classmethod
    def get_root_group(cls, kp: PyKeePass) -> Group:
        root = kp.root_group
        if not isinstance(root, KpGroup):
            raise TypeError("The vault has no root group")

        return cls._group_from_kp_group(root)

    @classmethod
    def get_recycle_bin(cls, kp: PyKeePass) -> Group | None:
        """None if the vault has no recycle bin, or if it is damaged."""
        try:
            recycle_bin = cls._find_recycle_bin(kp)
        except DeleteGroupError:
            return None
        return cls._group_from_kp_group(recycle_bin) if recycle_bin else None

    @classmethod
    def create_new_group(cls, create_group_data: CreateGroup, kp: PyKeePass) -> Group:

        parent_group = cls._find_kp_group(
            group_id=create_group_data.parent_group.id, kp=kp
        )

        name = create_group_data.name

        new_kp_group: KpGroup = kp.add_group(parent_group, name)

        return cls._group_from_kp_group(new_kp_group)

    @classmethod
    def delete_group(cls, group: Group, kp: PyKeePass) -> None:
        """Deletes the group forever, without using the recycle bin."""
        kp.delete_group(cls._find_kp_group(group.id, kp))

    @classmethod
    def move_to_recycle_bin(cls, group: Group, kp: PyKeePass) -> None:
        """Creates the recycle bin if the vault has none. Raises `DeleteGroupError` if it can't."""
        kp_group = cls._find_kp_group(group.id, kp)
        cls._check_can_be_deleted(kp_group, kp)

        now = datetime.now(UTC)
        if kp.recyclebin_group is None:
            cls._create_recycle_bin(kp, now)

        kp.trash_group(kp_group)
        # KeePass needs this date to know where the group goes when it merges two vaults
        kp_group._set_times_property("LocationChanged", now)

    @classmethod
    def rename_group(cls, rename_group_data: RenameGroup, kp: PyKeePass) -> Group:

        new_name = rename_group_data.new_name
        group_id = rename_group_data.group.id

        kp_group = cls._find_kp_group(group_id, kp)
        kp_group.name = new_name
        kp_group.touch(modify=True)

        return cls._group_from_kp_group(kp_group)

    @classmethod
    def copy_group(cls, group: Group, kp: PyKeePass) -> Any:
        """A copy of the group as it is in `kp`, to use it later in `restore_group`."""
        return deepcopy(cls._find_kp_group(group.id, kp)._element)

    @classmethod
    def restore_group(cls, group: Group, old_copy: Any, kp: PyKeePass) -> None:
        """Leave the group exactly as it was in the copy, also its dates."""
        element = cls._find_kp_group(group.id, kp)._element
        element.getparent().replace(element, old_copy)

    @staticmethod
    def copy_vault(kp: PyKeePass) -> Any:
        """A copy of everything in `kp`, to use it later in `restore_vault`."""
        return deepcopy(kp.tree)

    @staticmethod
    def restore_vault(old_copy: Any, kp: PyKeePass) -> None:
        kp.payload.xml = old_copy

    # ---- Private Methods -----
    @staticmethod
    def _find_kp_group(group_id: UUID, kp: PyKeePass) -> KpGroup:
        kp_group = kp.find_groups(uuid=group_id, first=True)

        if isinstance(kp_group, KpGroup):
            return kp_group

        raise GroupNotFoundError("The group doesn't exist in the vault")

    @staticmethod
    def _create_recycle_bin(kp: PyKeePass, now: datetime) -> None:
        """Like the one of KeePass: its passwords are not offered in searches or auto-type."""
        recycle_bin: Any = kp._create_or_get_recyclebin_group(icon="43")
        recycle_bin._set_subelement_text("EnableAutoType", "False")
        recycle_bin._set_subelement_text("EnableSearching", "False")

        changed = kp.tree.find("Meta/RecycleBinChanged")
        if changed is not None:
            changed.text = kp._encode_time(now)

    @staticmethod
    def _find_recycle_bin(kp: PyKeePass) -> KpGroup | None:
        try:
            recycle_bin = kp.recyclebin_group
        except (AttributeError, TypeError, ValueError) as error:  # not a valid id
            raise DeleteGroupError("This vault's recycle bin is damaged.") from error

        if recycle_bin == kp.root_group:
            raise DeleteGroupError("This vault's recycle bin is damaged.")
        return recycle_bin if isinstance(recycle_bin, KpGroup) else None

    @classmethod
    def _check_can_be_deleted(cls, kp_group: KpGroup, kp: PyKeePass) -> None:
        """pykeepass doesn't check most of this."""
        if (
            len(kp.find_groups(uuid=kp_group.uuid) or []) > 1
        ):  # it could delete the other one
            raise DeleteGroupError("Two groups of this vault have the same id.")

        recycle_bin = cls._find_recycle_bin(kp)
        if recycle_bin is None:
            return
        if kp_group == recycle_bin:
            raise DeleteGroupError("The recycle bin can't be deleted.")
        if recycle_bin._element in kp_group._element.iterancestors():
            raise DeleteGroupError("This group is already in the recycle bin.")
        if kp_group._element in recycle_bin._element.iterancestors():
            raise DeleteGroupError("The recycle bin is inside this group.")

    @classmethod
    def _group_from_kp_group(cls, kp_group: KpGroup) -> Group:
        return Group(
            id=kp_group.uuid,
            name=kp_group.name or "",
            entries=EntriesOperations.get_entries_from_kp_groups(kp_group),
            sub_groups=[cls._group_from_kp_group(sub) for sub in kp_group.subgroups],
        )
