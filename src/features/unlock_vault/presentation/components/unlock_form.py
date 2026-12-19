from pathlib import Path

from textual.app import ComposeResult
from textual.containers import Horizontal, Vertical
from textual.widgets import Button, Static

from shared.components import (
    ActionButton,
    Field,
    FilePicker,
    Panel,
    PasswordInput,
    TextInput,
    Toggle,
)
from shared.utils import short_path


class UnlockForm(Vertical):
    """ "Open vault" box: the vault file, the master password and the Unlock / New vault buttons."""

    DEFAULT_CSS = """
    UnlockForm {
        width: 60;
        height: auto;
    }

    UnlockForm .row {
        height: auto;
    }

    UnlockForm .row > TextInput {
        width: 1fr;
    }

    UnlockForm .row > ActionButton {
        margin-left: 1;
    }

    UnlockForm #actions {
        height: auto;
    }

    UnlockForm #new-vault {
        margin-left: 2;
    }

    UnlockForm #key-file {
        width: 1fr;
        height: 3;
        content-align: right middle;
        color: $fg-muted;
    }
    """

    def __init__(self, vault_path: str = "", **kwargs) -> None:
        super().__init__(**kwargs)
        self._initial_vault_path = vault_path

    def compose(self) -> ComposeResult:
        with Panel(title="Open vault", subtitle="KDBX 4", id="unlock-panel"):
            with Field("Vault"), Horizontal(classes="row"):
                yield TextInput(self._initial_vault_path, id="vault")
                yield ActionButton("Choose…", id="choose")
            yield Field("Master password", PasswordInput(id="password"))

            with Horizontal(id="actions"):
                yield ActionButton("Unlock", variant="primary", id="unlock")
                yield ActionButton("New vault", id="new-vault")
                yield Static("▬ key file", id="key-file")

    @property
    def vault_path(self) -> str:
        return self.query_one("#vault", TextInput).value.strip()

    def use_vault(self, path: str) -> None:
        """Writes the vault in the field and moves to the password, ready to type it."""
        self.query_one("#vault", TextInput).value = path
        self.focus_password()

    def focus_password(self) -> None:
        self.app.start_editing(self.query_one("#password", PasswordInput))  # pyright: ignore[reportAttributeAccessIssue]

    def toggle_password_visibility(self) -> None:
        toggle = self.query_one("#password Toggle", Toggle)
        toggle.value = not toggle.value

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "choose":
            event.stop()
            self._choose_vault()

    def _choose_vault(self) -> None:
        def use_chosen_file(file: Path | None) -> None:
            if file is not None:
                self.use_vault(short_path(file))

        self.app.push_screen(
            FilePicker(Path(self.vault_path or "~"), ".kdbx"), use_chosen_file
        )
