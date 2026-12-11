from textual.app import ComposeResult
from textual.containers import Horizontal
from textual.screen import Screen
from textual.widgets import Footer, Static

from shared.components import ActionButton, AppHeader, Dropdown, Field, Panel, PasswordInput


class UnlockVaultScreen(Screen):
    """Screen to open a vault with the master password."""

    DEFAULT_CSS = """
    UnlockVaultScreen {
        align: center middle;
    }

    UnlockVaultScreen #unlock-panel {
        width: 60;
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
    """

    def compose(self) -> ComposeResult:
        yield AppHeader()

        with Panel(title="Open vault", subtitle="KDBX 4", accent=True, id="unlock-panel"):
            yield Field(
                "Vault",
                Dropdown(
                    [("~/vaults/personal.kdbx", "personal"), ("~/vaults/work.kdbx", "work")],
                    value="personal",
                    allow_blank=False,
                    id="vault",
                ),
            )
            yield Field("Master password", PasswordInput(id="password"))

            with Horizontal(id="actions"):
                yield ActionButton("Unlock", variant="primary", id="unlock")
                yield ActionButton("New vault", id="new-vault")
                yield Static("▬ key file", id="key-file")

        yield Footer()

    def on_mount(self) -> None:
        self.query_one("#password", PasswordInput).focus()
