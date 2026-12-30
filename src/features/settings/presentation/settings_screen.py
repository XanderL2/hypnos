from pathlib import Path
from typing import ClassVar

from textual import getters
from textual.app import ComposeResult
from textual.binding import Binding, BindingType
from textual.containers import VerticalScroll
from textual.screen import Screen
from textual.widgets import Input

from core.base_app.base_app import BaseApp
from core.vault import VaultChangedError, VaultOperations
from shared.components import AppFooter, AppHeader, Panel
from shared.errors import FormError

from ..data.identity_operations import IdentityOperations
from .components.identity_fields import IdentityFields
from .components.theme_picker import ThemePicker


class SettingsScreen(Screen):
    """Screen with the settings of the app and, if there is one open, the ones of the vault."""

    app = getters.app(BaseApp)

    SUB_TITLE = "Settings"

    BINDINGS: ClassVar[list[BindingType]] = [
        Binding("t", "next_theme", "Change theme"),
        Binding("escape", "dismiss", "Back", key_display="q"),
        Binding("ctrl+s", "save", "Save", key_display="^s", priority=True),
    ]

    DEFAULT_CSS = """
    SettingsScreen {
        align: center top;
    }

    SettingsScreen #scroll {
        width: 100;
        max-width: 100%;
        height: 1fr;
        margin-top: 1;
        scrollbar-size-vertical: 1;
    }

    SettingsScreen Panel {
        margin-bottom: 1;
    }

    /* Small terminals, like 80x24 */
    SettingsScreen.-short Panel > .panel--body { padding: 0 2; }
    """

    def compose(self) -> ComposeResult:
        yield AppHeader()

        with VerticalScroll(id="scroll", can_focus=False):
            yield Panel(
                ThemePicker(), title="Theme · for the whole app", subtitle="q back"
            )

            session = self.app.vault_session
            if session is not None:
                file_name = Path(session.opened_vault.path).name
                identity = IdentityOperations.get_identity(session.kp)
                yield Panel(
                    IdentityFields(identity), title=f"Identity · only in {file_name}"
                )

        yield AppFooter(pinned=("save", "dismiss", "quit"))

    def on_mount(self) -> None:
        self.query_one(ThemePicker).enter()

    def check_action(self, action: str, parameters: tuple[object, ...]) -> bool | None:
        if action == "save":  # the theme is saved when you choose it
            return self.app.vault_session is not None
        return super().check_action(action, parameters)

    # ── Handlers ──────────────────────────────────────────

    def action_next_theme(self) -> None:
        self.query_one(ThemePicker).choose_next()

    def on_input_submitted(self, event: Input.Submitted) -> None:
        if event.input.id in ("name", "email"):
            event.stop()
            self.action_save()

    def action_save(self) -> None:
        """Runs with `^s`, `:w` and enter."""
        session = self.app.vault_session
        if session is None or not self.is_active:
            return

        kp = session.kp
        old_copy = None
        fields = self.query_one(IdentityFields)

        try:
            fields.check_data()
            if not fields.has_changes:
                return

            old_copy = VaultOperations.copy_vault(kp)
            identity = fields.identity
            IdentityOperations.change_identity(identity, kp)
            VaultOperations.save(session)
            fields.show_saved(identity)
            self.notify("Identity saved!")

        except FormError as error:
            self.notify(str(error), severity="error")

        except VaultChangedError:
            VaultOperations.restore_vault(old_copy, kp)
            self.notify(
                "Another program changed this vault. Lock it and open it again.",
                severity="error",
            )

        except OSError:
            VaultOperations.restore_vault(old_copy, kp)
            self.notify(
                "The identity could not be saved. Check the vault's folder and try again.",
                severity="error",
            )
