from typing import ClassVar

from textual import getters
from textual.app import ComposeResult
from textual.binding import Binding, BindingType
from textual.containers import Horizontal
from textual.content import Content
from textual.screen import ModalScreen
from textual.widgets import Button, Input, Static

from core.base_app.base_app import BaseApp
from shared.components import ActionButton, AppFooter, Field, Panel, TextInput
from shared.utils import has_control_characters

from ..domain.groups_entities import Group, RenameGroup


class RenameGroupScreen(ModalScreen):
    """Window to change the name of a group."""

    AUTO_FOCUS = ""

    BINDINGS: ClassVar[list[BindingType]] = [
        Binding("escape", "dismiss", "Cancel", key_display="q")
    ]

    DEFAULT_CSS = """
    RenameGroupScreen {
        align: center middle;
        background: $bg-modal-dim 70%;
    }

    RenameGroupScreen #rename-group {
        width: 64;
        max-width: 100%;
    }

    RenameGroupScreen #rename-group > .panel--body {
        padding: 1 4;
    }

    RenameGroupScreen #rename-group > .panel--body,
    RenameGroupScreen #rename-group > .panel--subtitle {
        background: $bg-modal;
    }

    RenameGroupScreen #hints {
        height: 1;
    }

    RenameGroupScreen #old-name {
        width: 1fr;
        color: $fg-muted;
        text-wrap: nowrap;
        text-overflow: ellipsis;
    }

    RenameGroupScreen #name-hint {
        width: auto;

        &.-success { color: $success; }
        &.-error { color: $error; }
    }

    RenameGroupScreen #buttons {
        height: auto;
        align-horizontal: right;
    }

    RenameGroupScreen #cancel {
        margin-right: 2;
    }
    """

    app = getters.app(BaseApp)

    def __init__(self, group: Group, parent_group: Group) -> None:
        """`parent_group` is the one that has `group` inside."""
        super().__init__()
        self._group = group
        self._parent_group = parent_group
        self._old_name = " ".join(group.name.split())  # in one line, to show it

    def compose(self) -> ComposeResult:
        with Panel(
            title="Rename group", subtitle="esc cancel", accent=True, id="rename-group"
        ):
            with Field("New name"):
                yield TextInput(self._old_name, id="name", select_on_focus=False)
                with Horizontal(id="hints"):
                    yield Static(Content(f"before: {self._old_name}"), id="old-name")
                    yield Static(id="name-hint")

            with Horizontal(id="buttons"):
                yield ActionButton("Cancel", id="cancel")
                yield ActionButton("Save", variant="primary", id="save")

        yield AppFooter()

    def on_mount(self) -> None:
        self._update_hint()
        self.app.start_editing(self.query_one("#name", TextInput))  # pyright: ignore[reportAttributeAccessIssue]

    # ── Handlers ──────────────────────────────────────────

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "cancel":
            self.dismiss()
        elif event.button.id == "save":
            self._rename_group()

    def on_input_submitted(self, event: Input.Submitted) -> None:
        if event.input.id == "name":
            event.stop()
            self._rename_group()

    def on_input_changed(self) -> None:
        self._update_hint()

    def _rename_group(self) -> None:
        """Runs with the Save button and with enter."""
        # TODO: your logic here, with the data of `self._get_form_data()`

    # ── Private methods ──────────────────────────────────────────

    def _get_form_data(self) -> RenameGroup:
        return RenameGroup(
            group=self._group,
            new_name=self.query_one("#name", TextInput).value.strip(),
        )

    def _update_hint(self) -> None:
        new_name = self._get_form_data().new_name
        error = ""
        if has_control_characters(new_name):
            error = "can't be used"
        elif self._parent_group.has_sub_group(new_name, ignore=self._group):
            error = "already used"

        hint = self.query_one("#name-hint", Static)
        hint.set_class(bool(error), "-error")
        hint.set_class(not error, "-success")
        if not new_name or new_name == self._old_name:
            hint.update("")
        else:
            hint.update(f" · ✗ {error}" if error else " · ✓ available")
