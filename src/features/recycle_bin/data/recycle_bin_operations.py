import struct
from datetime import UTC, datetime
from typing import Any

from lxml.builder import E
from lxml.etree import SubElement
from pykeepass.entry import Entry as KpEntry
from pykeepass.group import Group as KpGroup
from pykeepass.pykeepass import PyKeePass

from features.entries import EntriesOperations, Entry
from features.groups import Group, GroupOperations
from shared.kp_tools import attachments_in, delete_unused_attachments, move_item

from ..domain.recycle_bin_entities import DeletedItem, RestoreItem
from ..domain.recycle_bin_errors import RecycleBinError


class RecycleBinOperations:
    """The recycle bin is a normal group of the vault, and the vault saves which one it is."""

    @classmethod
    def get_recycle_bin(cls, kp: PyKeePass) -> Group | None:
        """Only its id and name: what is inside is in `get_deleted_items`.

        None if the vault has no recycle bin, or if it is damaged.
        """
        try:
            recycle_bin = cls._find_recycle_bin(kp)
        except RecycleBinError:
            return None
        return Group(recycle_bin.uuid, recycle_bin.name or "") if recycle_bin else None

    @classmethod
    def get_deleted_items(cls, kp: PyKeePass) -> list[DeletedItem]:
        """What is directly inside the recycle bin: first the groups, then the entries."""
        try:
            recycle_bin = cls._find_recycle_bin(kp)
        except RecycleBinError:
            return []
        if recycle_bin is None:
            return []

        groups = [
            DeletedItem(GroupOperations.group_from_kp_group(group), cls._date_of(group))
            for group in recycle_bin.subgroups
        ]
        entries = [
            DeletedItem(
                EntriesOperations.entry_from_kp_entry(entry), cls._date_of(entry)
            )
            for entry in recycle_bin.entries
        ]
        return groups + entries

    @classmethod
    def move_group_to_recycle_bin(cls, group: Group, kp: PyKeePass) -> None:
        """Creates the recycle bin if the vault has none."""
        kp_group = GroupOperations.find_kp_group(group.id, kp)
        cls._check_can_be_moved(kp_group, kp)

        now = datetime.now(UTC)
        recycle_bin = cls._find_recycle_bin(kp) or cls._create_recycle_bin(kp, now)
        move_item(kp_group, recycle_bin, now)

    @classmethod
    def move_entry_to_recycle_bin(cls, entry: Entry, kp: PyKeePass) -> None:
        """Creates the recycle bin if the vault has none."""
        kp_entry = EntriesOperations.find_kp_entry(entry.id, kp)
        cls._check_id_is_unique(kp_entry, kp)
        if cls._is_deleted(kp_entry, kp):
            raise RecycleBinError("This entry is already in the recycle bin.")

        now = datetime.now(UTC)
        recycle_bin = cls._find_recycle_bin(kp) or cls._create_recycle_bin(kp, now)
        move_item(kp_entry, recycle_bin, now)

    @classmethod
    def restore(cls, restore_data: RestoreItem, kp: PyKeePass) -> None:
        kp_item = cls._find_deleted(restore_data.item, kp)
        parent_group = GroupOperations.find_kp_group(restore_data.parent_group.id, kp)
        cls._check_id_is_unique(parent_group, kp)

        if parent_group == cls._find_recycle_bin(kp) or cls._is_deleted(
            parent_group, kp
        ):
            raise RecycleBinError("Choose a group that is not in the recycle bin.")

        move_item(kp_item, parent_group, datetime.now(UTC))

    @classmethod
    def delete_forever(cls, item: DeletedItem, kp: PyKeePass) -> None:
        """Only for what is already in the recycle bin."""
        cls._delete([cls._find_deleted(item, kp)], kp)

    @classmethod
    def empty_recycle_bin(cls, kp: PyKeePass) -> None:
        """Deletes forever everything inside. The recycle bin stays."""
        recycle_bin = cls._find_recycle_bin(kp)
        if recycle_bin is not None:
            cls._delete([*recycle_bin.subgroups, *recycle_bin.entries], kp)

    # ---- Private Methods -----
    @staticmethod
    def _find_recycle_bin(kp: PyKeePass) -> KpGroup | None:
        if not (kp.tree.findtext("Meta/RecycleBinUUID") or "").strip():
            return None

        try:
            recycle_bin = kp.recyclebin_group
        except (AttributeError, TypeError, ValueError) as error:  # not a valid id
            raise RecycleBinError("This vault's recycle bin is damaged.") from error

        if not isinstance(recycle_bin, KpGroup):
            return None

        # If it could be a normal group, emptying it would delete things that are not deleted
        is_repeated = len(kp.find_groups(uuid=recycle_bin.uuid) or []) > 1
        is_nothing = recycle_bin.uuid.int == 0  # an id of zeros means "no recycle bin"
        if recycle_bin == kp.root_group or is_repeated or is_nothing:
            raise RecycleBinError("This vault's recycle bin is damaged.")
        return recycle_bin

    @staticmethod
    def _create_recycle_bin(kp: PyKeePass, now: datetime) -> KpGroup:
        """Like the one of KeePass: its passwords are not offered in searches or auto-type."""
        meta: Any = kp.tree.find("Meta")
        bin_id = meta.find("RecycleBinUUID")
        if bin_id is None:
            bin_id = SubElement(meta, "RecycleBinUUID")
        bin_id.text = "AAAAAAAAAAAAAAAAAAAAAA=="  # zeros: pykeepass needs an id to read

        recycle_bin: Any = kp._create_or_get_recyclebin_group(icon="43")
        recycle_bin._set_subelement_text("EnableAutoType", "False")
        recycle_bin._set_subelement_text("EnableSearching", "False")

        changed = kp.tree.find("Meta/RecycleBinChanged")
        if changed is not None:
            changed.text = kp._encode_time(now)
        return recycle_bin

    @classmethod
    def _find_deleted(cls, item: DeletedItem, kp: PyKeePass) -> KpGroup | KpEntry:
        if isinstance(item.content, Group):
            kp_item = GroupOperations.find_kp_group(item.content.id, kp)
        else:
            kp_item = EntriesOperations.find_kp_entry(item.content.id, kp)

        cls._check_id_is_unique(kp_item, kp)
        if not cls._is_deleted(kp_item, kp):
            raise RecycleBinError("This is not in the recycle bin anymore.")
        return kp_item

    @classmethod
    def _is_deleted(cls, kp_item: KpGroup | KpEntry, kp: PyKeePass) -> bool:
        """If it is inside the recycle bin, at any level."""
        recycle_bin = cls._find_recycle_bin(kp)
        return (
            recycle_bin is not None
            and recycle_bin._element in kp_item._element.iterancestors()
        )

    @classmethod
    def _check_can_be_moved(cls, kp_group: KpGroup, kp: PyKeePass) -> None:
        """pykeepass doesn't check most of this."""
        cls._check_id_is_unique(kp_group, kp)

        recycle_bin = cls._find_recycle_bin(kp)
        if recycle_bin is None:
            return
        if kp_group == recycle_bin:
            raise RecycleBinError("The recycle bin can't be deleted.")
        if cls._is_deleted(kp_group, kp):
            raise RecycleBinError("This group is already in the recycle bin.")
        if kp_group._element in recycle_bin._element.iterancestors():
            raise RecycleBinError("The recycle bin is inside this group.")

    @staticmethod
    def _check_id_is_unique(kp_item: KpGroup | KpEntry, kp: PyKeePass) -> None:
        """With a repeated id, the change could be made in the other one."""
        is_group = isinstance(kp_item, KpGroup)
        find = kp.find_groups if is_group else kp.find_entries
        if len(find(uuid=kp_item.uuid) or []) > 1:
            kind = "groups" if is_group else "entries"
            raise RecycleBinError(f"Two {kind} of this vault have the same id.")

    @staticmethod
    def _date_of(kp_item: KpGroup | KpEntry) -> datetime | None:
        """When it was moved to the recycle bin."""
        try:
            return kp_item._get_times_property("LocationChanged")
        except (ValueError, OverflowError, struct.error):  # not a valid date
            return None

    @classmethod
    def _delete(cls, kp_items: list[KpGroup | KpEntry], kp: PyKeePass) -> None:
        """pykeepass only takes them out of the tree. This also deletes their attached files."""
        attachments: set[int] = set()
        deleted_ids: set[str] = set()
        for kp_item in kp_items:
            attachments |= attachments_in(kp_item._element)
            deleted_ids |= cls._ids_in(kp_item._element)
            kp_item.delete()

        # A repeated id can still be in the vault, and then it is not deleted
        cls._remember_deletions(deleted_ids - cls._ids_in(kp.tree.getroot()), kp)

        delete_unused_attachments(attachments, kp)

    @staticmethod
    def _ids_in(element: Any) -> set[str]:
        """Of the groups and entries, but not of the old versions of the entries."""
        items = "descendant-or-self::*[self::Group or self::Entry]"
        return set(element.xpath(f"{items}[not(parent::History)]/UUID/text()"))

    @staticmethod
    def _remember_deletions(deleted_ids: set[str], kp: PyKeePass) -> None:
        """Without this list, KeePass would bring them back when it merges two vaults."""
        root: Any = kp.tree.getroot().find("Root")
        deleted_objects: Any = root.find("DeletedObjects")
        if deleted_objects is None:
            deleted_objects = E.DeletedObjects()
            root.append(deleted_objects)

        now = kp._encode_time(datetime.now(UTC))
        for deleted_id in deleted_ids:
            deleted_objects.append(
                E.DeletedObject(E.UUID(deleted_id), E.DeletionTime(now))
            )
