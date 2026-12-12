from pathlib import Path

from textual.app import ComposeResult
from textual.containers import Horizontal, VerticalScroll
from textual.content import Content
from textual.screen import Screen
from textual.widgets import Button, Collapsible, Input, Static

from core.vault import ENCRYPTION, Vault, VaultOperations
from shared.components import (
    ActionButton,
    Alert,
    AppFooter,
    AppHeader,
    Field,
    FolderPicker,
    Panel,
    RadioGroup,
    StrengthMeter,
    TextInput,
    short_path,
)

def password_strength(password: str) -> int:
    """Strength from 0 (empty) to 5 (very strong), from its length and kinds of characters."""

    if not password:
        return 0
    kinds = sum([
        any(char.islower() for char in password),
        any(char.isupper() for char in password),
        any(char.isdigit() for char in password),
        any(not char.isalnum() for char in password),
    ])
    score = 1 + (len(password) >= 8) + (len(password) >= 14) + (len(password) >= 20) + (kinds >= 3)
    return min(score, 5)



class CreateVaultScreen(Screen):
    """Screen to create a new vault: name, folder, master password and advanced options."""

    SUB_TITLE = "New vault"

    DEFAULT_CSS = """
    CreateVaultScreen {
        align: center middle;
    }

    CreateVaultScreen #scroll {
        width: 84;
        height: auto;
        max-height: 100%;
        scrollbar-size-vertical: 1;
    }

    CreateVaultScreen #new-vault > .panel--body {
        background: $bg-modal;
        padding: 1 2 0 2;
    }

    CreateVaultScreen #new-vault > .panel--subtitle {
        background: $background;
    }

    CreateVaultScreen .row {
        height: auto;
    }

    CreateVaultScreen .row > TextInput {
        width: 1fr;
    }

    CreateVaultScreen .row > ActionButton {
        margin-left: 1;
    }

    CreateVaultScreen #save-path {
        color: $fg-muted;
    }

    CreateVaultScreen #advanced {
        background: transparent;
        border: none;
        padding: 0;
        margin: 0;

        & > CollapsibleTitle {
            padding: 0;
            color: $fg-secondary;
            background: transparent;

            &:hover {
                background: transparent;
                color: $fg;
            }
            &:focus {
                background: transparent;
                color: $accent;
                text-style: underline;
            }
        }
        & > Contents {
            margin: 0 0 1 1;
            padding: 0 0 0 2;
            border-left: solid $line-border;
        }
    }

    CreateVaultScreen .setting {
        height: 1;
    }

    CreateVaultScreen .setting-label {
        width: 22;
        height: 100%;
        content-align: left middle;
        color: $fg-muted;
    }

    CreateVaultScreen #buttons {
        height: auto;
        margin: 1 0 1 0;
        align-horizontal: right;
    }

    CreateVaultScreen #cancel {
        margin-right: 2;
    }
    """

    def compose(self) -> ComposeResult:
        yield AppHeader()

        with VerticalScroll(id="scroll", can_focus=False):

            with Panel(title="New vault", subtitle="q cancel", accent=True, id="new-vault"):

                yield Field("Name", TextInput("database_name", id="name"))

                with Field("Folder"):
                    with Horizontal(classes="row"):
                        yield TextInput("~/Sync/vaults/", id="folder")
                        yield ActionButton("Choose…", id="choose")
                    yield Static(id="save-path")

                with Field("Master password"):
                    yield TextInput(password=True, id="password")
                    yield StrengthMeter(id="strength")

                yield Field("Repeat password", TextInput(password=True, id="repeat"), id="repeat-field")

                with Collapsible(
                    title="Advanced",
                    collapsed=True,
                    collapsed_symbol="▸",
                    expanded_symbol="▾",
                    id="advanced",
                ):
                    with Horizontal(classes="setting"):
                        yield Static("Cipher", classes="setting-label")
                        yield RadioGroup("ChaCha20", "AES-256", id="cipher")

                yield Alert(
                    "If you forget the master password, there is no way to recover the vault.",
                    tone="warning",
                )

                with Horizontal(id="buttons"):
                    yield ActionButton("Cancel", id="cancel")
                    yield ActionButton("Create vault", variant="primary", id="create")

        yield AppFooter()

    def on_mount(self) -> None:
        self._update_save_path()
        self.app.start_editing(self.query_one("#name", TextInput))

    # ── Live updates while typing ──────────────────────────────────────

    def on_input_changed(self, event: Input.Changed) -> None:
        if event.input.id in ("name", "folder"):
            self._update_save_path()
        elif event.input.id in ("password", "repeat"):
            self._update_password_checks()

    def _vault_path(self) -> str:
        name = self.query_one("#name", TextInput).value.strip() or "vault"
        folder = self.query_one("#folder", TextInput).value.strip().rstrip("/") or "."
        return f"{folder}/{name}.kdbx"

    def _update_save_path(self) -> None:
        text = Content.assemble("will be saved as ", (self._vault_path(), "$fg-secondary"))
        self.query_one("#save-path", Static).update(text)

    def _update_password_checks(self) -> None:
        password = self.query_one("#password", TextInput).value
        repeat = self.query_one("#repeat", TextInput).value
        self.query_one("#strength", StrengthMeter).level = password_strength(password)

        field = self.query_one("#repeat-field", Field)
        if not repeat:
            field.set_hint("")
        elif repeat == password:
            field.set_hint("✓ match", "success")
        else:
            field.set_hint("✗ don't match", "error")

    # ── Buttons and shortcuts ──────────────────────────────────────────

    def on_button_pressed(self, event: Button.Pressed) -> None:

        if event.button.id == "cancel":
            self.app.pop_screen()
        elif event.button.id == "create":
            self._create_vault()
        elif event.button.id == "choose":
            self._choose_folder()

    def _choose_folder(self) -> None:
        folder_input = self.query_one("#folder", TextInput)

        def use_folder(folder: Path | None) -> None:
            if folder is not None:
                folder_input.value = short_path(folder).rstrip("/") + "/"

        self.app.push_screen(FolderPicker(Path(folder_input.value or "~")), use_folder)

    def on_input_submitted(self, event: Input.Submitted) -> None:
        if event.input.id in ("name", "folder", "password", "repeat"):
            event.stop()
            self._create_vault()

    def _create_vault(self) -> None:
        name = self.query_one("#name", TextInput).value.strip()
        password = self.query_one("#password", TextInput).value
        repeat = self.query_one("#repeat", TextInput).value

        error = self._form_error(name, password, repeat)

        if error:
            self.notify(error, severity="error")
            return

        cipher = self.query_one("#cipher", RadioGroup).value
        vault = Vault(
            path=Path(self._vault_path()).expanduser(),
            name=name,
            password=password,
            encryption=ENCRYPTION.AES_256 if cipher == "AES-256" else ENCRYPTION.CHA_CHA_20,
        )

        try:
            VaultOperations().create_vault(vault)
        except FileExistsError:
            self.notify("A vault with that name already exists in this folder.", severity="error")
            return
        except OSError as exc:
            self.notify(f"The vault could not be saved: {exc}", severity="error")
            return

        self.notify(f"Vault created: {vault.path}")
        self.app.pop_screen()



    def _form_error(self, name: str, password: str, repeat: str) -> str | None:
        """Returns the first problem in the form, or None if everything is right."""

        if not name:
            return "Write a name for the vault."
        if len(password) < 8:
            return "The master password needs at least 8 characters."
        if password != repeat:
            return "The two passwords don't match."
        return None
