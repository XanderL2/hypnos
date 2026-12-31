from pathlib import Path

from textual.app import ComposeResult
from textual.containers import Horizontal, Vertical
from textual.widgets import Button, Input, Static

from core.vault import UnlockVault
from shared.components import (
    ActionButton,
    Field,
    FilePicker,
    Panel,
    PasswordInput,
    TextInput,
    Toggle,
)
from shared.errors import FormError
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

    def __init__(self, initial_vault_path: str | None = None, **kwargs) -> None:
        super().__init__(**kwargs)
        self._initial_vault_path = initial_vault_path

    def compose(self) -> ComposeResult:
        with Panel(title="Open vault", subtitle="KDBX 4", id="unlock-panel"):
            with Field("Vault"), Horizontal(classes="row"):
                yield TextInput(
                    self._initial_vault_path,
                    placeholder="Example: ~/Documents/my-vault.kdbx",
                    id="vault",
                )
                yield ActionButton("Choose…", id="choose")
            yield Field("Master password", PasswordInput(id="password"))

            with Horizontal(id="actions"):
                yield ActionButton("Unlock", variant="primary", id="unlock")
                yield ActionButton("New vault", id="new-vault")
                yield Static("▬ key file", id="key-file")

    @property
    def vault_path(self) -> str:
        return self.query_one("#vault", TextInput).value.strip()

    @property
    def password(self) -> str:
        return self.query_one("#password TextInput", TextInput).value

    def use_vault(self, path: str) -> None:
        """Writes the vault in the field and moves to the password, ready to type it."""
        self.query_one("#vault", TextInput).value = path
        self.focus_password()

    def clear_password(self) -> None:
        self.query_one("#password TextInput", TextInput).value = ""
        self.query_one("#password Toggle", Toggle).value = False

    def focus_password(self) -> None:
        self.app.start_editing(self.query_one("#password TextInput", TextInput))  # pyright: ignore[reportAttributeAccessIssue]

    def toggle_password_visibility(self) -> None:
        toggle = self.query_one("#password Toggle", Toggle)
        toggle.value = not toggle.value

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "choose":
            event.stop()
            self._choose_vault()

    def on_input_submitted(self, event: Input.Submitted) -> None:
        """Enter in any field does the same as the Unlock button."""
        event.stop()
        if event.input.id != "vault" and not event.value:
            return  # an extra enter, pressed while the vault was being created
        button = self.query_one("#unlock", ActionButton)
        button.call_later(button.press)  # a direct press() would not reach the screen

    def get_valid_data(self) -> UnlockVault:
        """The vault to unlock. Raise a `FormError` if something is wrong."""
        try:
            self._validate_form()
        except PermissionError as error:  # the folder of the vault can not be read
            raise FormError("You don't have permission to read this vault.") from error

        path = str(Path(self.vault_path).expanduser())
        return UnlockVault(path=path, password=self.password)

    def _validate_form(self) -> None:
        """Raise a `FormError` with the first problem in the form."""

        if not self.vault_path:
            raise FormError("Choose a vault.")
        if not self._vault_exists():
            raise FormError("That vault file doesn't exist.")
        if not self.password:
            raise FormError("Write the master password.")

    def _vault_exists(self) -> bool:
        try:
            return Path(self.vault_path).expanduser().is_file()
        except PermissionError:
            raise
        except (OSError, RuntimeError):  # too long, or the home of an unknown user
            return False

    def _choose_vault(self) -> None:
        def use_chosen_file(file: Path | None) -> None:
            if file is not None:
                self.use_vault(short_path(file))

        self.app.push_screen(
            FilePicker(Path(self.vault_path or "~"), ".kdbx"), use_chosen_file
        )
