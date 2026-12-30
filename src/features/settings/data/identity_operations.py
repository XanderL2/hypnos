from typing import Any

from lxml.builder import E
from lxml.etree import SubElement
from pykeepass.pykeepass import PyKeePass

from ..domain.settings_entities import Identity

NAME_KEY = "password_manager.identity.name"
EMAIL_KEY = "password_manager.identity.email"


class IdentityOperations:
    """Keeps the identity in the `CustomData` of the vault: the place for the data of each program.

    It is encrypted like the rest of the file, and KeePass doesn't show it as an entry.
    """

    @classmethod
    def get_identity(cls, kp: PyKeePass) -> Identity:
        return Identity(name=cls._read(NAME_KEY, kp), email=cls._read(EMAIL_KEY, kp))

    @classmethod
    def change_identity(cls, identity: Identity, kp: PyKeePass) -> None:
        cls._write(NAME_KEY, identity.name, kp)
        cls._write(EMAIL_KEY, identity.email, kp)

    # ---- Private Methods -----
    @classmethod
    def _read(cls, key: str, kp: PyKeePass) -> str:
        items = cls._find_items(key, kp)
        return (items[0].findtext("Value") or "").strip() if items else ""

    @classmethod
    def _write(cls, key: str, value: str, kp: PyKeePass) -> None:
        for item in cls._find_items(key, kp):
            item.getparent().remove(item)
        if not value:
            return

        meta: Any = kp.tree.find("Meta")
        custom_data = meta.find("CustomData")
        if custom_data is None:
            custom_data = SubElement(meta, "CustomData")
        custom_data.append(E.Item(E.Key(key), E.Value(value)))

    @staticmethod
    def _find_items(key: str, kp: PyKeePass) -> list[Any]:
        items: Any = kp.tree.findall("Meta/CustomData/Item")
        return [item for item in items if item.findtext("Key") == key]
