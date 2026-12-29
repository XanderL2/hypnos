from uuid import UUID

from pykeepass.entry import Entry as KpEntry
from pykeepass.group import Group as KpGroup
from pykeepass.pykeepass import PyKeePass

from ..domain.entries_entities import Entry
from ..domain.entries_errors import EntryNotFoundError


class EntriesOperations:
    @classmethod
    def get_entries_from_kp_groups(cls, kp_group: KpGroup) -> list[Entry]:

        kp_entries: list[KpEntry] = kp_group.entries
        entries = [cls.entry_from_kp_entry(e) for e in kp_entries]

        return entries

    # ---- For the operations of other modules -----
    @staticmethod
    def find_kp_entry(entry_id: UUID, kp: PyKeePass) -> KpEntry:
        kp_entry = kp.find_entries(uuid=entry_id, first=True)

        if isinstance(kp_entry, KpEntry):
            return kp_entry

        raise EntryNotFoundError("The entry doesn't exist in the vault")

    @staticmethod
    def entry_from_kp_entry(kp_entry: KpEntry) -> Entry:
        return Entry(
            id=kp_entry.uuid,
            title=kp_entry.title or "",
            username=kp_entry.username or "",
            password=kp_entry.password or "",
            notes=kp_entry.notes or "",
            url=kp_entry.url or "",
        )
