import os
import shutil
import tempfile
from pathlib import Path


def save_file(path: Path, data: bytes) -> None:
    """Save the whole file or nothing: if something fails, the old file is still there.

    It writes a temporary file first, and then puts it in the place of the old one.
    A new file can only be read by its owner. An old one keeps its permissions.
    """
    path = path.resolve()  # if it is a link, save the real file
    if path.exists() and not os.access(path, os.W_OK):
        raise PermissionError("The file is read only")
    descriptor, temporary = tempfile.mkstemp(dir=path.parent, prefix=".saving-")

    try:
        with open(descriptor, "wb") as file:
            file.write(data)
            file.flush()
            os.fsync(file.fileno())
        if path.exists():
            shutil.copymode(path, temporary)
        os.replace(temporary, path)
    except BaseException:
        os.remove(temporary)
        raise
