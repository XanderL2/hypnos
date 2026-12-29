import struct
from datetime import date, datetime, time
from uuid import UUID

from pykeepass.entry import Entry as KpEntry
from pykeepass.group import Group as KpGroup
from pykeepass.pykeepass import PyKeePass

from ..domain.entries_entities import CreateEntry, Entry
from ..domain.entries_errors import EntryGroupError, EntryNotFoundError


class EntriesOperations:
    @classmethod
    def get_entries_from_kp_groups(cls, kp_group: KpGroup) -> list[Entry]:

        kp_entries: list[KpEntry] = kp_group.entries
        entries = [cls.entry_from_kp_entry(e) for e in kp_entries]

        return entries

    @classmethod
    def create_entry(cls, entry_data: CreateEntry, kp: PyKeePass) -> Entry:
        expires_on = entry_data.expires_on

        new_kp_entry = kp.add_entry(
            destination_group=cls._find_group(entry_data.group_id, kp),
            title="",
            username="",
            password=entry_data.password,
            url=entry_data.url,
            notes=entry_data.notes,
            # It expires when that day starts, in the time zone of the computer
            expiry_time=datetime.combine(expires_on, time()).astimezone()
            if expires_on
            else None,
            force_creation=True,  # two entries can have the same title and username
        )

        # Not in `add_entry`: it searches for them, and that fails if they have a "
        new_kp_entry.title = entry_data.title
        new_kp_entry.username = entry_data.username

        return cls.entry_from_kp_entry(new_kp_entry)

    # ---- For the operations of other modules -----
    @staticmethod
    def find_kp_entry(entry_id: UUID, kp: PyKeePass) -> KpEntry:
        kp_entry = kp.find_entries(uuid=entry_id, first=True)

        if isinstance(kp_entry, KpEntry):
            return kp_entry

        raise EntryNotFoundError("The entry doesn't exist in the vault")

    @classmethod
    def entry_from_kp_entry(cls, kp_entry: KpEntry) -> Entry:
        return Entry(
            id=kp_entry.uuid,
            title=kp_entry.title or "",
            username=kp_entry.username or "",
            password=kp_entry.password or "",
            notes=kp_entry.notes or "",
            url=kp_entry.url or "",
            expires_on=cls._expiry_date(kp_entry),
            modified_at=cls._read_time(kp_entry, "LastModificationTime"),
        )

    # ---- Private Methods -----
    @staticmethod
    def _find_group(group_id: UUID, kp: PyKeePass) -> KpGroup:
        """Not with `GroupOperations`: it already imports this module."""
        kp_groups = kp.find_groups(uuid=group_id) or []

        if not kp_groups:
            raise EntryGroupError("This group doesn't exist anymore.")
        if len(kp_groups) > 1:
            raise EntryGroupError("Two groups of this vault have the same id.")
        return kp_groups[0]

    @classmethod
    def _expiry_date(cls, kp_entry: KpEntry) -> date | None:
        times = kp_entry._element.find("Times")
        if times is None or (times.findtext("Expires") or "").lower() != "true":
            return None

        expires_at = cls._read_time(kp_entry, "ExpiryTime")
        try:
            return expires_at.astimezone().date() if expires_at else None
        except (ValueError, OverflowError):  # the first or the last day that exists
            return None

    @staticmethod
    def _read_time(kp_entry: KpEntry, name: str) -> datetime | None:
        """None if the vault doesn't have this date, or if it is not valid."""
        try:
            return kp_entry._get_times_property(name)
        except (ValueError, OverflowError, struct.error):
            return None
