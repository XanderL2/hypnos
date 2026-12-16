from textual.app import ComposeResult
from textual.containers import Horizontal, Vertical
from textual.screen import Screen
from textual.widgets import Button, ListView, Static

from features.create_vault import CreateVaultScreen
from shared.components import AppFooter, AppHeader

from .components.brand import Brand
from .components.recent_vaults import RecentVaults
from .components.unlock_form import UnlockForm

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

    UnlockVaultScreen #panels {
        width: auto;
        height: auto;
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
            yield Brand()

            with Horizontal(id="panels"):
                yield UnlockForm(vault_path=RECENT_VAULTS[0][0])
                yield RecentVaults(RECENT_VAULTS)

            yield Static("Locks after 5 min of inactivity", id="security-info")

        yield AppFooter()

    def on_mount(self) -> None:
        self.query_one(UnlockForm).focus_password()

    def action_toggle_visibility(self) -> None:
        self.query_one(UnlockForm).toggle_password_visibility()

    def action_lock(self) -> None:
        self.notify("The vault is already locked.")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "new-vault":
            self.app.push_screen(CreateVaultScreen())

    def on_list_view_selected(self, event: ListView.Selected) -> None:
        self.query_one(UnlockForm).use_vault(event.item.name)
