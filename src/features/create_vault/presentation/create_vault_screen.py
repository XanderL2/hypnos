from pathlib import Path

from textual import getters
from textual.app import ComposeResult
from textual.containers import Horizontal, VerticalScroll
from textual.screen import Screen
from textual.widgets import Button, Input

from core.app_data import RecentVault
from core.base_app.base_app import BaseApp
from core.vault import CreateVault, VaultOperations
from shared.components import (
    ActionButton,
    Alert,
    AppFooter,
    AppHeader,
    Panel,
    TextInput,
)
from shared.errors import FormError
from shared.utils import has_control_characters

from .components.advanced_options import AdvancedOptions
from .components.master_password_fields import MasterPasswordFields
from .components.vault_location_fields import VaultLocationFields


class CreateVaultScreen(Screen[Path]):
    """Screen to create a new vault: name, folder, master password and advanced options."""

    app = getters.app(BaseApp)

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

        with (
            VerticalScroll(id="scroll", can_focus=False),
            Panel(title="New vault", subtitle="q cancel", accent=True, id="new-vault"),
        ):
            yield VaultLocationFields(id="location")
            yield MasterPasswordFields(id="passwords")
            yield AdvancedOptions(id="advanced")

            yield Alert(
                "If you forget the master password, there is no way to recover the vault.",
                tone="warning",
            )

            with Horizontal(id="buttons"):
                yield ActionButton("Cancel", id="cancel")
                yield ActionButton(
                    "Create vault",
                    variant="primary",
                    when_pressed=self._create_vault,
                    id="create",
                )

        yield AppFooter()

    def on_mount(self) -> None:
        self.app.start_editing(self.query_one("#name", TextInput))  # pyright: ignore[reportAttributeAccessIssue]

    # ── Buttons and shortcuts ──────────────────────────────────────────

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "cancel":
            self.app.pop_screen()

    def on_input_submitted(self, event: Input.Submitted) -> None:
        if event.input.id in ("name", "folder", "password", "repeat"):
            event.stop()
            self._create_vault()

    # ── Handlers ──────────────────────────────────────────
    def _create_vault(self) -> None:
        if not self.is_active:  # enter was pressed twice
            return

        try:
            self._validate_form()

            new_vault = self._get_form_data()
            VaultOperations.create_vault(new_vault)

            self.app.add_recent_vault(RecentVault(entries=0, path=new_vault.path))

            self.notify(f"Vault created: {new_vault.path}", markup=False)
            self.dismiss(new_vault.path)

        except FormError as error:
            self.notify(str(error), severity="error")
        except FileExistsError:
            self.notify(
                "A vault with that name already exists in this folder.",
                severity="error",
            )
        except PermissionError:
            self.notify(
                "The vault could not be saved: you don't have permission in this folder.",
                severity="error",
            )
        except OSError as exc:
            self.notify(
                f"The vault could not be saved: {exc}", severity="error", markup=False
            )

    # ── Private methods ──────────────────────────────────────────
    def _get_form_data(self) -> CreateVault:

        location = self.query_one(VaultLocationFields)
        passwords = self.query_one(MasterPasswordFields)
        create_default_groups = self.query_one(AdvancedOptions).wants_default_groups

        return CreateVault(
            path=location.vault_path,
            name=location.vault_name,
            password=passwords.password,
            encryption=self.query_one(AdvancedOptions).encryption,
            create_default_groups=create_default_groups,
        )

    def _validate_form(self) -> None:
        """Raise a `FormError` with the first problem in the form."""

        location = self.query_one(VaultLocationFields)
        name = location.vault_name
        passwords = self.query_one(MasterPasswordFields)

        if not name:
            raise FormError("Write a name for the vault.")
        if has_control_characters(name):
            raise FormError("The name has characters that can't be used.")
        try:
            folder = location.vault_path.parent
        except RuntimeError as error:  # like "~ana/", if there is no user "ana"
            raise FormError("That folder doesn't exist.") from error
        if folder.is_file():
            raise FormError("That is a file. Choose a folder.")
        if len(passwords.password) < 8:
            raise FormError("The master password needs at least 8 characters.")
        if passwords.password != passwords.repeat:
            raise FormError("The two passwords don't match.")
