from typing import ClassVar

from textual import getters
from textual.app import ComposeResult
from textual.binding import Binding, BindingType
from textual.containers import Horizontal
from textual.content import Content
from textual.screen import ModalScreen
from textual.widgets import Button, Input, Select, Static

from core.base_app.base_app import BaseApp
from core.vault import VaultChangedError, VaultOperations
from shared.components import ActionButton, AppFooter, Dropdown, Field, Panel, TextInput
from shared.errors import FormError

from ..data.group_operations import GroupOperations
from ..domain.groups_entities import (
    MAX_NAME_LENGTH,
    CreateGroup,
    Group,
    is_valid_group_name,
)
from ..domain.groups_errors import GroupError


class CreateGroupScreen(ModalScreen):
    """Window to create a group, at the top level or inside another group."""

    AUTO_FOCUS = ""

    BINDINGS: ClassVar[list[BindingType]] = [
        Binding("escape", "dismiss", "Cancel", key_display="q")
    ]

    DEFAULT_CSS = """
    CreateGroupScreen {
        align: center middle;
        background: $bg-modal-dim 70%;
    }

    CreateGroupScreen #new-group {
        width: 76;
        max-width: 100%;
    }

    CreateGroupScreen #new-group > .panel--body {
        padding: 1 4;
    }

    CreateGroupScreen #new-group > .panel--body,
    CreateGroupScreen #new-group > .panel--subtitle {
        background: $bg-modal;
    }

    CreateGroupScreen .hint {
        color: $fg-muted;

        &.-success { color: $success; }
        &.-error { color: $error; }
    }

    CreateGroupScreen #buttons {
        height: auto;
        align-horizontal: right;
    }

    CreateGroupScreen #cancel {
        margin-right: 2;
    }
    """

    app = getters.app(BaseApp)

    def __init__(self, root_group: Group, selected_group: Group | None = None) -> None:
        """`selected_group` is the one chosen in "Inside of" when the window opens."""
        super().__init__()
        self._root_group = root_group
        self._selected_group = selected_group or root_group
        self._groups_by_id = {root_group.id: root_group}

    def compose(self) -> ComposeResult:
        options = [
            ("None", self._root_group.id),
            *self._group_options(self._root_group),
        ]

        with Panel(title="New group", subtitle="q cancel", accent=True, id="new-group"):
            with Field("Name"):
                yield TextInput(id="name")
                yield Static(id="name-hint", classes="hint")

            with Field("Inside of"):
                yield Dropdown(
                    options,
                    value=self._selected_group.id,
                    allow_blank=False,
                    id="parent",
                )
                yield Static(id="parent-hint", classes="hint")

            with Horizontal(id="buttons"):
                yield ActionButton("Cancel", id="cancel")
                yield ActionButton("Create group", variant="primary", id="create")

        yield AppFooter()

    def on_mount(self) -> None:
        self._update_hints()
        self.app.start_editing(self.query_one("#name", TextInput))  # pyright: ignore[reportAttributeAccessIssue]

    # ── Handlers ──────────────────────────────────────────

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "cancel":
            self.dismiss()
        elif event.button.id == "create":
            self._create_group()

    def on_input_submitted(self, event: Input.Submitted) -> None:
        if event.input.id == "name":
            event.stop()
            self._create_group()

    def on_input_changed(self) -> None:
        self._update_hints()

    def on_select_changed(self) -> None:
        self._update_hints()

    def _create_group(self) -> None:

        session = self.app.vault_session

        if session is None or not self.is_active:
            return

        kp = session.kp
        new_group = None

        try:
            self._validate_form()
            create_group_data = self._get_form_data()

            new_group = GroupOperations.create_new_group(create_group_data, kp)
            VaultOperations.save(session)
            self.app.refresh_vault_session()

            self.notify("Group created!")
            self.dismiss()

        except (FormError, GroupError) as error:
            self.notify(str(error), severity="error")

        except VaultChangedError:
            if new_group:
                GroupOperations.delete_group(new_group, kp)

            self.notify(
                "Another program changed this vault. Lock it and open it again.",
                severity="error",
            )

        except OSError:
            if new_group:
                GroupOperations.delete_group(new_group, kp)

            self.notify(
                "The group could not be saved. Check the vault's folder and try again.",
                severity="error",
            )

    # ── Private methods ──────────────────────────────────────────
    def _validate_form(self) -> None:
        """Raise a `FormError` with the first problem in the form."""

        data = self._get_form_data()

        if not data.name:
            raise FormError("Write a name for the group.")
        if len(data.name) > MAX_NAME_LENGTH:
            raise FormError(f"The name can have {MAX_NAME_LENGTH} letters at most.")
        if not is_valid_group_name(data.name):
            raise FormError("The name has characters that can't be used.")
        if data.parent_group.has_sub_group(data.name):
            raise FormError("There is already a group with that name.")

    def _get_form_data(self) -> CreateGroup:
        return CreateGroup(
            name=self.query_one("#name", TextInput).value.strip(),
            parent_group=self._groups_by_id[self.query_one("#parent", Select).value],  # pyright: ignore[reportArgumentType]
        )

    def _group_options(
        self, parent: Group, path: str = ""
    ) -> list[tuple[Content, object]]:
        """All the groups inside `parent`, with their path: "Personal / Mail"."""
        options = []
        for group in parent.sub_groups:
            self._groups_by_id[group.id] = group
            options.append((Content(path + group.name), group.id))
            options.extend(self._group_options(group, f"{path}{group.name} / "))
        return options

    def _update_hints(self) -> None:
        data = self._get_form_data()
        is_used = data.parent_group.has_sub_group(data.name)
        is_forbidden = not is_valid_group_name(data.name)

        name_hint = self.query_one("#name-hint", Static)
        name_hint.set_class(is_used or is_forbidden, "-error")
        name_hint.set_class(not (is_used or is_forbidden), "-success")
        if not data.name:
            name_hint.update("")
        elif is_forbidden:
            name_hint.update("✗ this name can't be used")
        elif is_used:
            name_hint.update("✗ there is already a group with that name")
        else:
            name_hint.update("✓ there is no group with that name")

        self.query_one("#parent-hint", Static).update(
            "will be a main group"
            if data.parent_group is self._root_group
            else 'will be a subgroup · choose "None" for a main group'
        )
