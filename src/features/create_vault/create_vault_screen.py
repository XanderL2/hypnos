import secrets

from textual.app import ComposeResult
from textual.containers import Horizontal, VerticalScroll
from textual.content import Content
from textual.screen import Screen
from textual.widgets import Button, Collapsible, Input, Static

from shared.components import (
    ActionButton,
    Alert,
    AppFooter,
    AppHeader,
    Dropdown,
    Field,
    Panel,
    RadioGroup,
    StrengthMeter,
    TextInput,
    Toggle,
)

PHRASE_WORDS = [
    "anchor", "battery", "candle", "correct", "falcon", "garden", "harbor", "horse",
    "island", "jacket", "lantern", "marble", "meadow", "orange", "pepper", "planet",
    "pocket", "river", "rocket", "silver", "staple", "thunder", "velvet", "window",
]

UNLOCK_TIMES = [("0.5 s", "0.5"), ("1 s", "1"), ("2 s", "2"), ("5 s", "5")]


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


def new_passphrase(words: int = 4) -> str:
    """Random words joined with dashes, easy to remember and hard to guess."""
    return "-".join(secrets.choice(PHRASE_WORDS) for _ in range(words))


class CreateVaultScreen(Screen):
    """Screen to create a new vault: name, folder, master password and advanced options."""

    SUB_TITLE = "new vault"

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

    CreateVaultScreen #unlock-time {
        width: 10;
        height: 1;

        & > SelectCurrent {
            height: 1;
            border: none;
            padding: 0 1;
        }
        &:focus > SelectCurrent {
            border: none;
            background: $accent-dark;
        }
    }

    CreateVaultScreen .setting-note {
        width: auto;
        height: 100%;
        margin-left: 2;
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
                yield Field("Name", TextInput("personal", id="name"))

                with Field("Folder"):
                    with Horizontal(classes="row"):
                        yield TextInput("~/Sync/vaults/", id="folder")
                        yield ActionButton("Choose…", id="choose")
                    yield Static(id="save-path")

                with Field("Master password"):
                    with Horizontal(classes="row"):
                        yield TextInput(password=True, id="password")
                        yield ActionButton("⟳ phrase", id="phrase")
                    yield StrengthMeter(id="strength")

                yield Field("Repeat password", TextInput(password=True, id="repeat"), id="repeat-field")

                with Collapsible(
                    title="Advanced",
                    collapsed=False,
                    collapsed_symbol="▸",
                    expanded_symbol="▾",
                    id="advanced",
                ):
                    with Horizontal(classes="setting"):
                        yield Static("Cipher", classes="setting-label")
                        yield RadioGroup("ChaCha20", "AES-256", id="cipher")
                    with Horizontal(classes="setting"):
                        yield Static("Unlock time", classes="setting-label")
                        yield Dropdown(UNLOCK_TIMES, value="1", allow_blank=False, id="unlock-time")
                        yield Static("more time, more secure", classes="setting-note")
                    with Horizontal(classes="setting"):
                        yield Static("Compression", classes="setting-label")
                        yield Toggle(value=True, id="compression")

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
        elif event.button.id == "phrase":
            self.action_generator()
        elif event.button.id == "choose":
            self.notify("Choosing a folder is not available yet.", severity="warning")

    def on_input_submitted(self, event: Input.Submitted) -> None:
        if event.input.id in ("name", "folder", "password", "repeat"):
            event.stop()
            self._create_vault()

    def action_generator(self) -> None:
        """^g on this screen: fill both password boxes with a new passphrase."""
        phrase = new_passphrase()
        self.query_one("#password", TextInput).value = phrase
        self.query_one("#repeat", TextInput).value = phrase
        self.notify(f"New passphrase: {phrase}")

    def _create_vault(self) -> None:
        name = self.query_one("#name", TextInput).value.strip()
        password = self.query_one("#password", TextInput).value
        repeat = self.query_one("#repeat", TextInput).value

        if not name:
            self.notify("Write a name for the vault.", severity="error")
        elif len(password) < 8:
            self.notify("The master password needs at least 8 characters.", severity="error")
        elif password != repeat:
            self.notify("The two passwords don't match.", severity="error")
        else:
            self.notify(f"Saving vaults is not available yet ({self._vault_path()}).", severity="warning")
