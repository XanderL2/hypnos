from pathlib import Path

from textual.app import ComposeResult
from textual.containers import Horizontal, Vertical
from textual.screen import Screen
from textual.widgets import Button, ListView, Static

from features.create_vault import CreateVaultScreen
from shared.components import (
    ActionButton,
    AppFooter,
    AppHeader,
    Field,
    FilePicker,
    ItemList,
    ListRow,
    Panel,
    PasswordInput,
    TextInput,
    Toggle,
    short_path,
)

LOGO = """\
╔═╗ ╔═╗ ╔═╗ ╔═╗
║ ║ ║ ║ ║ ║ ║ ║
╚═╝ ╚═╝ ╚═╝ ╚═╝"""

RECENT_VAULTS = [
    ("~/vaults/personal.kdbx", "2 h ago · 142 entries"),
    ("~/Sync/work.kdbx", "yesterday · 58 entries"),
    ("~/ops/servers.kdbx", "6 days ago · 23 entries"),
]


class UnlockVaultScreen(Screen):
    """Screen to open a vault with the master password."""

    TITLE = "MyApp"
    SUB_TITLE = "Unlock Vault"

    DEFAULT_CSS = """
    UnlockVaultScreen {
        align: center middle;
    }

    UnlockVaultScreen #content {
        width: auto;
        height: auto;
    }

    UnlockVaultScreen #logo {
        width: 100%;
        content-align: center middle;
        color: $accent;
        text-style: bold;
    }

    UnlockVaultScreen #tagline {
        width: 100%;
        content-align: center middle;
        color: $fg-muted;
        margin: 1 0 2 0;
    }

    UnlockVaultScreen #panels {
        width: auto;
        height: auto;
    }

    UnlockVaultScreen #unlock-panel {
        width: 60;
    }

    UnlockVaultScreen #recent-panel {
        width: 44;
        height: 100%;
        margin-left: 3;
    }

    UnlockVaultScreen #recent-panel > .panel--body {
        height: 100%;
        padding: 1;
    }

    UnlockVaultScreen .row {
        height: auto;
    }

    UnlockVaultScreen .row > TextInput {
        width: 1fr;
    }

    UnlockVaultScreen .row > ActionButton {
        margin-left: 1;
    }

    UnlockVaultScreen #actions {
        height: auto;
    }

    UnlockVaultScreen #new-vault {
        margin-left: 2;
    }

    UnlockVaultScreen #key-file {
        width: 1fr;
        height: 3;
        content-align: right middle;
        color: $fg-muted;
    }

    UnlockVaultScreen #security-info {
        width: 100%;
        content-align: center middle;
        color: $fg-muted;
        margin-top: 2;
    }
    """

    def compose(self) -> ComposeResult:
        yield AppHeader()

        with Vertical(id="content"):
            yield Static(LOGO, id="logo")
            yield Static("secrets that make no noise", id="tagline")

            with Horizontal(id="panels"):
                with Panel(title="Open vault", subtitle="KDBX 4", id="unlock-panel"):
                    with Field("Vault"):
                        with Horizontal(classes="row"):
                            yield TextInput(RECENT_VAULTS[0][0], id="vault")
                            yield ActionButton("Choose…", id="choose")
                    yield Field("Master password", PasswordInput(id="password"))

                    with Horizontal(id="actions"):
                        yield ActionButton("Unlock", variant="primary", id="unlock")
                        yield ActionButton("New vault", id="new-vault")
                        yield Static("▬ key file", id="key-file")

                with Panel(title="Recent", id="recent-panel"):
                    yield ItemList(*self._recent_rows(), id="recent")

            yield Static("Locks after 5 min of inactivity", id="security-info")

        yield AppFooter()

    def on_mount(self) -> None:
        self.app.start_editing(self.query_one("#password", PasswordInput))

    def action_toggle_visibility(self) -> None:
        toggle = self.query_one("#password Toggle", Toggle)
        toggle.value = not toggle.value

    def action_lock(self) -> None:
        self.notify("The vault is already locked.")

    def _recent_rows(self) -> list[ListRow]:
        rows = []
        for path, detail in RECENT_VAULTS:
            folder, file_name = path.rsplit("/", 1)
            rows.append(ListRow(file_name, f"{folder} · {detail}", name=path))
        return rows

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "new-vault":
            self.app.push_screen(CreateVaultScreen())
        elif event.button.id == "choose":
            self._choose_vault()

    def _choose_vault(self) -> None:
        vault_input = self.query_one("#vault", TextInput)

        def use_vault(file: Path | None) -> None:
            if file is not None:
                vault_input.value = short_path(file)
                self.app.start_editing(self.query_one("#password", PasswordInput))

        self.app.push_screen(FilePicker(Path(vault_input.value or "~"), ".kdbx"), use_vault)

    def on_list_view_selected(self, event: ListView.Selected) -> None:
        self.query_one("#vault", TextInput).value = event.item.name
        self.app.start_editing(self.query_one("#password", PasswordInput))
