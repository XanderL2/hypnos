import struct
from datetime import UTC, date, datetime, time
from typing import Any
from uuid import UUID

from lxml.etree import SubElement
from pykeepass.entry import Entry as KpEntry
from pykeepass.group import Group as KpGroup
from pykeepass.pykeepass import PyKeePass

from shared.kp_tools import (
    attachments_in,
    delete_unused_attachments,
    find_times,
    move_item,
    set_time,
)

from ..domain.entries_entities import CreateEntry, EditEntry, Entry
from ..domain.entries_errors import EntryError, EntryNotFoundError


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
            expiry_time=cls._start_of(expires_on) if expires_on else None,
            force_creation=True,  # two entries can have the same title and username
        )

        # Not in `add_entry`: it searches for them, and that fails if they have a "
        new_kp_entry.title = entry_data.title
        new_kp_entry.username = entry_data.username

        return cls.entry_from_kp_entry(new_kp_entry)

    @classmethod
    def edit_entry(cls, entry_data: EditEntry, kp: PyKeePass) -> bool:
        """Changes only what is different. False if there was nothing to change.

        The entry as it was before goes to its history, like in KeePass.
        """
        # First everything that can fail, so a refused change leaves nothing done
        kp_entry = cls._find_unique_kp_entry(entry_data.entry.id, kp)
        group_changed = kp_entry.group.uuid != entry_data.group_id
        new_group = cls._find_group(entry_data.group_id, kp) if group_changed else None

        now = datetime.now(UTC)
        changed_texts = cls._changed_texts(entry_data)
        date_changed = entry_data.expires_on != entry_data.entry.expires_on
        if changed_texts or date_changed:
            cls._save_history(kp_entry, kp)
            for name in changed_texts:
                setattr(kp_entry, name, getattr(entry_data, name))
            if date_changed:
                cls._set_expiry_date(kp_entry, entry_data.expires_on)
            set_time(kp_entry, "LastModificationTime", now)

        if new_group is not None:
            move_item(kp_entry, new_group, now)

        return bool(changed_texts) or date_changed or group_changed

    # ---- For the operations of other modules -----
    @staticmethod
    def find_kp_entry(entry_id: UUID, kp: PyKeePass) -> KpEntry:
        kp_entry = kp.find_entries(uuid=entry_id, first=True)

        if isinstance(kp_entry, KpEntry):
            return kp_entry

        raise EntryNotFoundError("The entry doesn't exist in the vault")

    @classmethod
    def entry_from_kp_entry(cls, kp_entry: KpEntry) -> Entry:
        # Not `kp_entry.title` and the others: each one searches the entry again
        fields = kp_entry._element.findall("String")
        texts = {f.findtext("Key"): f.findtext("Value") for f in reversed(fields)}
        return Entry(
            id=kp_entry.uuid,
            title=texts.get("Title") or "",
            username=texts.get("UserName") or "",
            password=texts.get("Password") or "",
            notes=texts.get("Notes") or "",
            url=texts.get("URL") or "",
            expires_on=cls._expiry_date(kp_entry),
            modified_at=cls._read_time(kp_entry, "LastModificationTime"),
        )

    # ---- Private Methods -----
    @staticmethod
    def _changed_texts(entry_data: EditEntry) -> list[str]:
        """Only their names: an error report would show the texts, like the password.

        The form takes out the spaces around some of them. That alone is not a change.
        """
        old = entry_data.entry
        changes = {
            "title": entry_data.title != old.title.strip(),
            "username": entry_data.username != old.username.strip(),
            "password": entry_data.password != old.password,
            "url": entry_data.url != old.url.strip(),
            "notes": entry_data.notes != old.notes,
        }
        return [name for name, has_changed in changes.items() if has_changed]

    @staticmethod
    def _save_history(kp_entry: KpEntry, kp: PyKeePass) -> None:
        """Keeps as many old versions as the vault says. The first ones are deleted."""
        kp_entry.save_history()

        try:
            max_items = int(kp.tree.findtext("Meta/HistoryMaxItems") or "")
        except ValueError:  # not a number
            return
        if max_items < 0:  # no limit
            return

        history: Any = kp_entry._element.find("History")
        attachments: set[int] = set()
        for old_version in history[: max(len(history) - max_items, 0)]:
            attachments |= attachments_in(old_version)
            history.remove(old_version)
        delete_unused_attachments(attachments, kp)

    @staticmethod
    def _start_of(day: date) -> datetime:
        """An entry expires when the day starts, in the time zone of the computer."""
        start = datetime.combine(day, time())
        try:
            return start.astimezone()
        except OSError:  # Windows has no time zones after the year 3000
            return start.replace(tzinfo=UTC)

    @classmethod
    def _set_expiry_date(cls, kp_entry: KpEntry, expires_on: date | None) -> None:
        times = find_times(kp_entry)
        if times.find("Expires") is None:
            SubElement(times, "Expires")
        kp_entry.expires = expires_on is not None
        if expires_on is not None:
            set_time(kp_entry, "ExpiryTime", cls._start_of(expires_on))

    @staticmethod
    def _find_unique_kp_entry(entry_id: UUID, kp: PyKeePass) -> KpEntry:
        """With a repeated id, the change could be made in the other one."""
        kp_entries = kp.find_entries(uuid=entry_id) or []

        if not kp_entries:
            raise EntryError("This entry doesn't exist anymore.")
        if len(kp_entries) > 1:
            raise EntryError("Two entries of this vault have the same id.")
        return kp_entries[0]

    @staticmethod
    def _find_group(group_id: UUID, kp: PyKeePass) -> KpGroup:
        """Not with `GroupOperations`: it already imports this module."""
        kp_groups = kp.find_groups(uuid=group_id) or []

        if not kp_groups:
            raise EntryError("This group doesn't exist anymore.")
        if len(kp_groups) > 1:
            raise EntryError("Two groups of this vault have the same id.")
        return kp_groups[0]

    @classmethod
    def _expiry_date(cls, kp_entry: KpEntry) -> date | None:
        times = kp_entry._element.find("Times")
        if times is None or (times.findtext("Expires") or "").lower() != "true":
            return None

        expires_at = cls._read_time(kp_entry, "ExpiryTime")
        if expires_at is None:
            return None
        try:
            return expires_at.astimezone().date()
        except (ValueError, OverflowError):  # the first or the last day that exists
            return date.min if expires_at.year == date.min.year else None
        except OSError:  # Windows has no time zones before 1970 or after the year 3000
            return expires_at.date()

    @staticmethod
    def _read_time(kp_entry: KpEntry, name: str) -> datetime | None:
        """None if the vault doesn't have this date, or if it is not valid."""
        try:
            return kp_entry._get_times_property(name)
        except (ValueError, OverflowError, struct.error):
            return None
