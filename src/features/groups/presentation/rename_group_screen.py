import re
from typing import ClassVar

from textual import getters
from textual.app import ComposeResult
from textual.binding import Binding, BindingType
from textual.containers import Horizontal
from textual.content import Content
from textual.screen import ModalScreen
from textual.widgets import Button, Input, Static

from core.base_app.base_app import BaseApp
from core.vault import VaultChangedError, VaultOperations
from shared.components import ActionButton, AppFooter, Field, Panel, TextInput
from shared.errors import FormError

from ..data.group_operations import GroupOperations
from ..domain.groups_entities import (
    MAX_NAME_LENGTH,
    Group,
    RenameGroup,
    is_valid_group_name,
)
from ..domain.groups_errors import GroupNotFoundError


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
        self._old_name = re.sub(r"\s", " ", group.name)  # in one line, to show it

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

        session = self.app.vault_session

        if session is None or not self.is_active:
            return

        kp = session.kp
        old_copy = None
        form_data = self._get_form_data()

        if not self._name_has_changed():
            self.dismiss()
            return

        try:
            self._validate_form()

            old_copy = GroupOperations.copy_group(self._group, kp)
            GroupOperations.rename_group(form_data, kp)
            VaultOperations.save(session)
            self.app.refresh_vault_session()

            self.notify("Group renamed!")
            self.dismiss()

        except FormError as error:
            self.notify(str(error), severity="error")

        except GroupNotFoundError:
            self.notify("This group doesn't exist anymore.", severity="error")

        except VaultChangedError:
            GroupOperations.restore_group(self._group, old_copy, kp)
            self.notify(
                "Another program changed this vault. Lock it and open it again.",
                severity="error",
            )

        except OSError:
            GroupOperations.restore_group(self._group, old_copy, kp)
            self.notify(
                "The group could not be renamed. Check the vault's folder and try again.",
                severity="error",
            )

    # ── Private methods ──────────────────────────────────────────
    def _validate_form(self) -> None:
        """Raise a `FormError` with the first problem in the form."""

        new_name = self._get_form_data().new_name

        if not new_name:
            raise FormError("Write a name for the group.")
        if len(new_name) > MAX_NAME_LENGTH:
            raise FormError(f"The name can have {MAX_NAME_LENGTH} letters at most.")
        if not is_valid_group_name(new_name):
            raise FormError("The name has characters that can't be used.")
        if self._parent_group.has_sub_group(new_name, ignore=self._group):
            raise FormError("There is already a group with that name.")

    def _name_has_changed(self) -> bool:
        written = self.query_one("#name", TextInput).value
        return written != self._old_name and written.strip() != self._group.name

    def _get_form_data(self) -> RenameGroup:
        return RenameGroup(
            group=self._group,
            new_name=self.query_one("#name", TextInput).value.strip(),
        )

    def _update_hint(self) -> None:
        new_name = self._get_form_data().new_name
        error = ""
        if not is_valid_group_name(new_name):
            error = "can't be used"
        elif self._parent_group.has_sub_group(new_name, ignore=self._group):
            error = "already used"

        hint = self.query_one("#name-hint", Static)
        hint.set_class(bool(error), "-error")
        hint.set_class(not error, "-success")
        if not new_name or not self._name_has_changed():
            hint.update("")
        else:
            hint.update(f" · ✗ {error}" if error else " · ✓ available")
