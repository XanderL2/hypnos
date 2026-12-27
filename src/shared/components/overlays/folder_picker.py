import os
from pathlib import Path
from typing import TYPE_CHECKING, ClassVar, cast

from textual.app import ComposeResult
from textual.binding import Binding, BindingType
from textual.containers import Horizontal
from textual.screen import ModalScreen
from textual.widgets import Button, ListView, Static

from shared.utils import short_path

from ..actions.action_button import ActionButton
from ..data_display.item_list import ItemList, ListRow
from ..layout.panel import Panel
from ..structure.app_footer import AppFooter

if TYPE_CHECKING:
    from shared.vim_app import VimApp


class FolderPicker(ModalScreen[Path | None]):
    """Window to choose a folder. Returns the chosen folder, or None if you cancel."""

    PICKER_TITLE = "Choose folder"
    CAN_USE_FOLDER = True
    """Show the "Use this folder" button. Subclasses that choose files turn it off."""

    BINDINGS: ClassVar[list[BindingType]] = [
        Binding("escape", "dismiss", "Cancel", key_display="q")
    ]

    DEFAULT_CSS = """
    FolderPicker {
        align: center middle;
        background: $bg-modal-dim 70%;
    }

    FolderPicker #picker {
        width: 70;
    }

    FolderPicker #picker > .panel--body {
        background: $bg-modal;
    }

    FolderPicker #picker > .panel--subtitle {
        background: $bg-modal;
    }

    FolderPicker #current {
        color: $fg-secondary;
        margin-bottom: 1;
    }

    FolderPicker #folders {
        height: 14;
    }

    FolderPicker #folders > ListItem {
        margin-bottom: 0;
    }

    FolderPicker #buttons {
        height: auto;
        margin: 1 0;
        align-horizontal: right;
    }

    FolderPicker #cancel {
        margin-right: 2;
    }
    """

    def __init__(self, start: Path) -> None:
        super().__init__()
        self._folder = self._existing_folder(start)

    def compose(self) -> ComposeResult:
        with Panel(
            title=self.PICKER_TITLE, subtitle="q cancel", accent=True, id="picker"
        ):
            yield Static(id="current", markup=False)
            yield ItemList(id="folders")
            with Horizontal(id="buttons"):
                yield ActionButton("Cancel", id="cancel")
                if self.CAN_USE_FOLDER:
                    yield ActionButton("Use this folder", variant="primary", id="use")
        yield AppFooter()

    async def on_mount(self) -> None:
        await self._show(self._folder)
        cast("VimApp", self.app).start_editing(self.query_one("#folders", ItemList))

    async def _show(self, folder: Path) -> None:
        folders = self.query_one("#folders", ItemList)
        try:
            subfolders = sorted(
                (
                    child
                    for child in folder.iterdir()
                    if child.is_dir() and not child.name.startswith(".")
                ),
                key=lambda child: child.name.lower(),
            )
            files = self._files(folder)
        except OSError:
            self.notify(
                f"Can't open {short_path(folder)}", severity="error", markup=False
            )
            if len(folders):  # stay in the folder you were in
                return
            subfolders, files = [], []

        self._folder = folder
        self.query_one("#current", Static).update(short_path(folder))

        await folders.clear()
        rows = [ListRow(child.name + "/", name=str(child)) for child in subfolders]
        rows += [ListRow(child.name, name=str(child)) for child in files]
        if folder.parent != folder:
            rows.insert(0, ListRow("..", name=str(folder.parent)))
        await folders.extend(rows)
        folders.index = 0

    def _files(self, folder: Path) -> list[Path]:
        """Files shown after the folders. None here: this window chooses folders."""
        return []

    def _existing_folder(self, folder: Path) -> Path:
        # The functions of `os.path` don't fail with strange paths, the ones of `Path` do
        folder = Path(os.path.expanduser(folder))
        while not os.path.isdir(folder) and folder.parent != folder:
            folder = folder.parent
        return folder if os.path.isdir(folder) else Path.home()

    async def on_list_view_selected(self, event: ListView.Selected) -> None:
        event.stop()
        if not self.is_active or event.item.name is None:
            return

        path = Path(event.item.name)
        if path.is_dir():
            await self._show(path)
        else:
            self.dismiss(path)

    def on_button_pressed(self, event: Button.Pressed) -> None:
        event.stop()
        if self.is_active:
            self.dismiss(self._folder if event.button.id == "use" else None)
