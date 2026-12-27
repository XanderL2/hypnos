from pathlib import Path

from .folder_picker import FolderPicker


class FilePicker(FolderPicker):
    """Window to choose a file that ends with `suffix` (like `.kdbx`). Returns the chosen file, or None if you cancel."""

    PICKER_TITLE = "Choose file"
    CAN_USE_FOLDER = False

    def __init__(self, start: Path, suffix: str) -> None:
        self._suffix = suffix
        super().__init__(start)

    def _files(self, folder: Path) -> list[Path]:
        return sorted(
            (
                child
                for child in folder.iterdir()
                if child.is_file() and child.suffix == self._suffix
            ),
            key=lambda child: child.name.lower(),
        )
