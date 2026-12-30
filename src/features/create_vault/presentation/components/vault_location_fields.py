from pathlib import Path

from textual.app import ComposeResult
from textual.containers import Horizontal, Vertical
from textual.content import Content
from textual.widgets import Button, Input, Static

from shared.components import ActionButton, Field, FolderPicker, TextInput
from shared.utils import short_path


class VaultLocationFields(Vertical):
    """Name and folder of the new vault, with a line that shows where it will be saved."""

    DEFAULT_CSS = """
    VaultLocationFields {
        height: auto;
    }

    VaultLocationFields .row {
        height: auto;
    }

    VaultLocationFields .row > TextInput {
        width: 1fr;
    }

    VaultLocationFields .row > ActionButton {
        margin-left: 1;
    }

    VaultLocationFields #save-path {
        color: $fg-muted;
    }
    """

    def compose(self) -> ComposeResult:
        yield Field("Name", TextInput("database_name", id="name"))

        with Field("Folder"):
            with Horizontal(classes="row"):
                yield TextInput("~/Sync/vaults/", id="folder")
                yield ActionButton("Choose…", id="choose")
            yield Static(id="save-path")

    def on_mount(self) -> None:
        self._update_save_path()

    @property
    def vault_name(self) -> str:
        return self.query_one("#name", TextInput).value.strip()

    @property
    def vault_path(self) -> Path:
        text = self._path_text()
        path = Path(text)
        if text.startswith(
            "~"
        ):  # `Path` changes "./~" into "~", which is another folder
            path = path.expanduser()
        return path.absolute()

    def _path_text(self) -> str:
        name = self.vault_name or "vault"
        folder = self.query_one("#folder", TextInput).value.strip() or "."
        folder = folder.rstrip("/")  # "/" becomes "", and then "/vault.kdbx"
        return f"{folder}/{name}.kdbx"

    def on_input_changed(self, event: Input.Changed) -> None:
        if event.input.id in ("name", "folder"):
            self._update_save_path()

    def _update_save_path(self) -> None:
        text = Content.assemble(
            "will be saved as ", (self._path_text(), "$fg-secondary")
        )
        self.query_one("#save-path", Static).update(text)

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "choose":
            event.stop()
            self._choose_folder()

    def _choose_folder(self) -> None:
        folder_input = self.query_one("#folder", TextInput)

        def use_folder(folder: Path | None) -> None:
            if folder is not None:
                folder_input.value = short_path(folder).rstrip("/") + "/"

        self.app.push_screen(FolderPicker(Path(folder_input.value or "~")), use_folder)
