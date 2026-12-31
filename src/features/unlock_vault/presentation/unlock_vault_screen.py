from datetime import datetime
from functools import partial
from pathlib import Path

from textual import getters
from textual.app import ComposeResult
from textual.containers import Horizontal, Vertical
from textual.screen import Screen
from textual.widgets import Button, ListView, Static

from core.app_data import RecentVault
from core.base_app.base_app import BaseApp
from core.vault import (
    DamagedVaultError,
    UnlockVault,
    VaultOperations,
    VaultPermissionError,
    WrongPasswordError,
)
from features.create_vault import CreateVaultScreen
from features.vault_browser import VaultBrowserScreen
from shared.components import AppFooter, AppHeader
from shared.errors import FormError
from shared.utils import short_path

from .components.brand import Brand
from .components.recent_vaults import RecentVaults
from .components.unlock_form import UnlockForm


class UnlockVaultScreen(Screen):
    """Screen to open a vault with the master password."""

    app = getters.app(BaseApp)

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

    /* Small terminals, like 80x24: the recent vaults go below the form */
    UnlockVaultScreen.-narrow #panels {
        layout: vertical;
    }

    UnlockVaultScreen.-narrow RecentVaults {
        width: 60;
        height: 14;
        margin: 1 0 0 0;
    }
    """

    def compose(self) -> ComposeResult:

        recent_vaults = self.app.app_data.recent_vaults
        last_vault_used_path = self._get_last_used_vault_path(
            recent_vaults=recent_vaults  # pyright: ignore[reportArgumentType]
        )

        yield AppHeader()

        with Vertical(id="content"):
            yield Brand()

            with Horizontal(id="panels"):
                yield UnlockForm(initial_vault_path=last_vault_used_path)
                yield RecentVaults(recent_vaults)  # pyright: ignore[reportArgumentType]

            minutes = self.app.LOCK_AFTER_MINUTES
            yield Static(f"Locks after {minutes} min of inactivity", id="security-info")

        yield AppFooter()

    def on_mount(self) -> None:
        self.focus_password()
        self.watch(self.app, "app_data", self._on_app_data_changed, init=False)

    def focus_password(self) -> None:
        self.query_one(UnlockForm).focus_password()

    def _on_app_data_changed(self) -> None:
        self.query_one(RecentVaults).refresh(recompose=True)

    # ------ Handlers -------
    def on_button_pressed(self, event: Button.Pressed) -> None:

        if event.button.id == "new-vault":
            self.app.push_screen(CreateVaultScreen(), self._use_new_vault)

        if event.button.id == "unlock":
            self._start_unlocking(event.button)

    def _use_new_vault(self, path: Path | None) -> None:
        if path is None:
            return

        form = self.query_one(UnlockForm)
        form.clear_password()  # it was for another vault
        form.use_vault(short_path(path))

    def _start_unlocking(self, button: Button) -> None:
        """The app stops while the key is calculated, so first it has to draw the "Wait…"."""
        try:
            vault = self.query_one(UnlockForm).get_valid_data()
        except FormError as error:
            self.notify(str(error), severity="error")
            return

        button.label = "Wait…"
        self.set_timer(0.05, partial(self._unlock_vault, vault, button))

    def _unlock_vault(self, vault: UnlockVault, button: Button) -> None:
        button.label = "Unlock"
        if not self.is_active:  # enter was pressed twice
            return

        try:
            vault_session = VaultOperations.unlock_vault(vault)
        except WrongPasswordError:
            self.notify("Wrong master password.", severity="error")
            return
        except VaultPermissionError:
            self.notify(
                "You don't have permission to read this vault.", severity="error"
            )
            return
        except DamagedVaultError:
            self.notify(
                "The vault could not be opened: the file may be damaged.",
                severity="error",
            )
            return

        self.app.vault_session = vault_session

        self.app.add_recent_vault(
            RecentVault(
                path=vault_session.opened_vault.path,
                entries=len(vault_session.opened_vault.root.all_entries()),
                last_opened=datetime.now(),
            )
        )

        self.query_one(UnlockForm).clear_password()
        self.app.push_screen(VaultBrowserScreen())

    def on_list_view_selected(self, event: ListView.Selected) -> None:
        self.query_one(UnlockForm).use_vault(event.item.name)  # pyright: ignore[reportArgumentType]

    def action_toggle_visibility(self) -> None:
        self.query_one(UnlockForm).toggle_password_visibility()

    def action_lock(self) -> None:
        self.notify("The vault is already locked.")

    # ------ Private methods -------
    def _get_last_used_vault_path(self, recent_vaults: list[RecentVault]) -> str | None:

        if not recent_vaults:
            return None

        last_vault_used = recent_vaults[0]
        last_vault_used_path = short_path(last_vault_used.path)

        return last_vault_used_path
