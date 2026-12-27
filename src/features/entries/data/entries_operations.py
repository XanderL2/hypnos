from pykeepass.entry import Entry as KpEntry
from pykeepass.group import Group as KpGroup

from ..entities.entries_entities import Entry


class EntriesOperations:

    @classmethod
    def get_entries_from_kp_groups(cls, kp_group: KpGroup) -> list[Entry]:

        kp_entries: list[KpEntry] = kp_group.entries
        entries = [cls._entry_from_kp_entry(e) for e in kp_entries]

        return entries


    @staticmethod
    def _entry_from_kp_entry(kp_entry: KpEntry) -> Entry:
        return Entry(
            id=kp_entry.uuid,
            title=kp_entry.title or "",
            username=kp_entry.username or "",
            password=kp_entry.password or "",
            notes=kp_entry.notes or "",
            url=kp_entry.url or "",
        )
