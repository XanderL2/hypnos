from dataclasses import dataclass, field
from uuid import UUID


@dataclass
class Entry:
    id: UUID
    username: str
    password: str = field(repr=False)  # never show it in the error reports
    url: str
    notes: str = field(repr=False)
    title: str = ""
