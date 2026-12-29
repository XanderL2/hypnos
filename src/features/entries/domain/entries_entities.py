from dataclasses import dataclass, field
from datetime import date, datetime
from uuid import UUID

MAX_TEXT_LENGTH = 1_000_000
"""Of each text of an entry. With 10 MB in one of them, the vault could not be opened again."""


@dataclass
class Entry:
    id: UUID
    username: str
    password: str = field(repr=False)  # never show it in the error reports
    url: str
    notes: str = field(repr=False)
    title: str = ""
    expires_on: date | None = None  # None if it never expires
    modified_at: datetime | None = None  # with time zone. None if it is not known


@dataclass
class CreateEntry:
    """Represents the data required to create a new entry"""

    title: str
    username: str
    password: str = field(repr=False)
    url: str
    notes: str = field(repr=False)
    group_id: UUID
    expires_on: date | None


@dataclass
class EditEntry:
    """Represents the data required to edit an entry"""

    entry: Entry
    title: str
    username: str
    password: str = field(repr=False)
    url: str
    notes: str = field(repr=False)
    group_id: UUID
    expires_on: date | None
