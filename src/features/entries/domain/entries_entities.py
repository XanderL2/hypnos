from dataclasses import dataclass
from uuid import UUID


@dataclass
class Entry:
    id: UUID
    username: str
    password: str
    url: str
    notes: str
    title: str = ""
