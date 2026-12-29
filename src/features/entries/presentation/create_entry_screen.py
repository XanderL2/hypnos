from datetime import date
from typing import ClassVar

from textual import getters
from textual.app import ComposeResult
from textual.binding import Binding, BindingType
from textual.screen import ModalScreen
from textual.widgets import Button, Input

from core.base_app.base_app import BaseApp
from core.vault import VaultChangedError, VaultOperations
from features.groups import Group
from shared.components import AppFooter, TextInput
from shared.errors import FormError

from ..data.entries_operations import EntriesOperations
from ..domain.entries_entities import CreateEntry
from ..domain.entries_errors import EntryGroupError
from .components.entry_form import EntryForm


class CreateEntryScreen(ModalScreen):
    """Window to create an entry."""

    AUTO_FOCUS = ""

    BINDINGS: ClassVar[list[BindingType]] = [
        Binding("escape", "dismiss", "Exit", key_display="q"),
        Binding("ctrl+s", "save", "Create", key_display="^s", priority=True),
    ]

    DEFAULT_CSS = """
    CreateEntryScreen {
        align: center middle;
        background: $bg-modal-dim 70%;
    }
    """

    app = getters.app(BaseApp)

    def __init__(self, root_group: Group, selected_group: Group | None = None) -> None:
        """`selected_group` is the one chosen in "Group" when the window opens."""
        super().__init__()
        self._root_group = root_group
        self._selected_group = selected_group

    def compose(self) -> ComposeResult:
        yield EntryForm(
            "New entry", "Create entry", self._root_group, self._selected_group
        )
        yield AppFooter(pinned=("save", "dismiss", "quit"))

    def on_mount(self) -> None:
        self.app.start_editing(self.query_one("#title", TextInput))

    # ── Handlers ──────────────────────────────────────────

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "cancel":
            self.dismiss()
        elif event.button.id == "save":
            self.action_save()

    def on_input_submitted(self, event: Input.Submitted) -> None:
        if event.input.id in ("title", "username", "password", "url", "expires"):
            event.stop()
            self.action_save()

    def action_save(self) -> None:
        """Runs with the button, `^s`, `:w` and enter."""
        self.app.run_after_typing(self._create_entry)

    def _create_entry(self) -> None:
        session = self.app.vault_session

        if session is None or not self.is_active:
            return

        kp = session.kp
        old_copy = None

        try:
            self._validate_form()

            old_copy = VaultOperations.copy_vault(kp)
            EntriesOperations.create_entry(self._get_form_data(), kp)
            VaultOperations.save(session)
            self.app.refresh_vault_session()

            self.notify("Entry created!")
            self.dismiss()

        except (FormError, EntryGroupError) as error:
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
                "The entry could not be saved. Check the vault's folder and try again.",
                severity="error",
            )

    # ── Private methods ──────────────────────────────────────────

    def _validate_form(self) -> None:
        """Raise a `FormError` with the first problem in the form."""
        form = self.query_one(EntryForm)
        form.check_data()

        if form.expires_on is not None and form.expires_on <= date.today():
            form.open_advanced()
            raise FormError("The expiry date has to be after today.")

    def _get_form_data(self) -> CreateEntry:
        form = self.query_one(EntryForm)
        return CreateEntry(
            title=form.entry_title,
            username=form.username,
            password=form.password,
            url=form.url,
            notes=form.notes,
            group_id=form.group_id,
            expires_on=form.expires_on,
        )
