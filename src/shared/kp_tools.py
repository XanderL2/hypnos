"""Changes that work the same for the groups and for the entries of pykeepass."""

from datetime import UTC, datetime
from typing import Any

from lxml.etree import SubElement
from pykeepass.entry import Entry as KpEntry
from pykeepass.group import Group as KpGroup
from pykeepass.pykeepass import PyKeePass


def find_times(kp_item: KpGroup | KpEntry) -> Any:
    """Where its dates are. Creates it if another program didn't write it."""
    element: Any = kp_item._element
    times = element.find("Times")
    return SubElement(element, "Times") if times is None else times


def set_time(kp_item: KpGroup | KpEntry, name: str, moment: datetime) -> None:
    times = find_times(kp_item)
    if times.find(name) is None:
        SubElement(times, name)
    # In UTC: pykeepass forgets the time zone in the vaults with KDBX 3.1
    kp_item._set_times_property(name, moment.astimezone(UTC))


def move_item(kp_item: KpGroup | KpEntry, parent: KpGroup, now: datetime) -> None:
    element: Any = kp_item._element
    previous = element.find("PreviousParentGroup")  # only in KDBX 4.1
    if previous is not None:
        previous.text = element.getparent().findtext("UUID")

    parent.append(kp_item)

    # KeePass needs this date to know where it goes when it merges two vaults
    set_time(kp_item, "LocationChanged", now)


def attachments_in(element: Any) -> set[int]:
    """Numbers of the attached files, also the ones of old versions of the entries."""
    references = element.xpath(".//Binary/Value/@Ref")
    return {int(number) for number in references if number.strip().isdecimal()}


def delete_unused_attachments(numbers: set[int], kp: PyKeePass) -> None:
    """Delete these attached files, but not the ones that an entry still uses."""
    unused = numbers - attachments_in(kp.tree.getroot())

    # From last to first: deleting one changes the number of the next ones
    for number in sorted(unused, reverse=True):
        _delete_attachment(number, kp)


def _delete_attachment(number: int, kp: PyKeePass) -> None:
    if kp.version >= (4, 0):
        if number < len(kp.binaries):
            kp.delete_binary(number)
        return

    # In old vaults each file has its number written, and `delete_binary` doesn't change it
    for file in kp.tree.xpath(f"Meta/Binaries/Binary[@ID = {number}]"):
        file.getparent().remove(file)
    for file in kp.tree.xpath(f"Meta/Binaries/Binary[@ID > {number}]"):
        file.set("ID", str(int(file.get("ID")) - 1))
    for value in kp.tree.xpath(f"//Entry/Binary/Value[@Ref > {number}]"):
        value.set("Ref", str(int(value.get("Ref")) - 1))
