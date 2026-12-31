from typing import ClassVar

from textual import getters
from textual.binding import Binding, BindingType
from textual.screen import ModalScreen
from textual.widgets import Button, Input

from core.base_app.base_app import BaseApp
from shared.components import TextInput

from ..discard_changes_screen import DiscardChangesScreen
from .entry_form import EntryForm


class EntryWindow(ModalScreen):
    """What the windows to create and to edit an entry have in common.

    They have an `EntryForm` inside, and an `action_save` to save it.
    """

    AUTO_FOCUS = ""

    BINDINGS: ClassVar[list[BindingType]] = [
        Binding("escape", "dismiss", "Cancel", key_display="q"),
    ]

    DEFAULT_CSS = """
    EntryWindow {
        align: center middle;
        background: $bg-modal-dim 70%;
    }
    """

    app = getters.app(BaseApp)

    def on_mount(self) -> None:
        self.app.start_editing(self.query_one("#title", TextInput))

    @property
    def has_changes(self) -> bool:
        """True if something would be lost by closing the window."""
        if not self.is_mounted or self._pruning:  # `_pruning`: the app is closing
            return False
        return self.query_one(EntryForm).has_changes

    # ── Handlers ──────────────────────────────────────────

    async def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "cancel":
            await self.action_dismiss()
        elif event.button.id == "save":
            self.action_save()

    def on_input_submitted(self, event: Input.Submitted) -> None:
        if event.input.id in ("title", "username", "password", "url", "expires"):
            event.stop()
            self.action_save()

    async def action_dismiss(self, result: object = None) -> None:
        """Runs with the Cancel button, `q` and `esc`. It asks first if there are changes."""
        if not self.is_active or self._pruning:
            return
        if self.has_changes:
            self.app.push_screen(DiscardChangesScreen(), self._close_if_accepted)
        else:
            self.dismiss()

    def _close_if_accepted(self, accepted: bool | None) -> None:
        if accepted and self.is_active:
            self.dismiss()

    def action_save(self) -> None:
        raise NotImplementedError
