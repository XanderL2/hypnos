import re
from typing import ClassVar

from textual import getters
from textual.app import ComposeResult
from textual.binding import Binding, BindingType
from textual.containers import Horizontal
from textual.content import Content
from textual.screen import ModalScreen
from textual.widgets import Button, Static

from core.base_app.base_app import BaseApp
from core.vault import VaultChangedError, VaultOperations
from features.recycle_bin import RecycleBinError, RecycleBinOperations
from shared.components import ActionButton, Alert, AppFooter, Panel

from ..domain.groups_entities import Group
from ..domain.groups_errors import GroupNotFoundError


class DeleteGroupScreen(ModalScreen):
    """Window to confirm that you want to delete a group."""

    AUTO_FOCUS = "#cancel"  # the safe button, so a quick enter deletes nothing

    BINDINGS: ClassVar[list[BindingType]] = [
        Binding("escape", "dismiss", "Cancel", key_display="q")
    ]

    DEFAULT_CSS = """
    DeleteGroupScreen {
        align: center middle;
        background: $bg-modal-dim 70%;
    }

    DeleteGroupScreen #delete-group {
        width: 64;
        max-width: 100%;
    }

    DeleteGroupScreen #delete-group > .panel--body {
        padding: 1 4;
        border: round $error;
        border-title-color: $error;
    }

    DeleteGroupScreen #delete-group > .panel--body,
    DeleteGroupScreen #delete-group > .panel--subtitle {
        background: $bg-modal;
    }

    DeleteGroupScreen #question {
        text-style: bold;
        text-wrap: nowrap;
        text-overflow: ellipsis;
    }

    DeleteGroupScreen #group-content {
        max-height: 3;
        color: $fg-muted;
    }

    DeleteGroupScreen Alert {
        margin: 1 0;
    }

    DeleteGroupScreen #buttons {
        height: auto;
        align-horizontal: right;
    }

    DeleteGroupScreen #cancel {
        margin-right: 2;
    }
    """

    app = getters.app(BaseApp)

    def __init__(self, group: Group) -> None:
        super().__init__()
        self._group = group

    def compose(self) -> ComposeResult:
        with Panel(title="Delete group", subtitle="q cancel", id="delete-group"):
            name = self._in_one_line(self._group.name)
            yield Static(Content(f"Delete «{name}»?"), id="question")
            yield Static(Content(self._content_text()), id="group-content")

            yield Alert(
                "The group and everything inside it will go to the recycle bin.\n"
                "[$fg-secondary]You can get it back from there until you empty it.[/]",
                tone="warning",
            )

            with Horizontal(id="buttons"):
                yield ActionButton("Cancel", id="cancel")
                yield ActionButton("Delete group", variant="danger", id="delete")

        yield AppFooter()

    # ── Handlers ──────────────────────────────────────────

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "cancel":
            self.dismiss()
        elif event.button.id == "delete":
            self._delete_group()

    def _delete_group(self) -> None:
        """Runs with the Delete button."""

        session = self.app.vault_session

        if session is None or not self.is_active:
            return

        kp = session.kp
        old_copy = VaultOperations.copy_vault(kp)

        try:
            RecycleBinOperations.move_group_to_recycle_bin(self._group, kp)
            VaultOperations.save(session)
            self.app.refresh_vault_session()

            self.notify("Group moved to the recycle bin!")
            self.dismiss()

        except RecycleBinError as error:
            self.notify(str(error), severity="error")

        except GroupNotFoundError:
            self.notify("This group doesn't exist anymore.", severity="error")

        except VaultChangedError:
            VaultOperations.restore_vault(old_copy, kp)
            self.notify(
                "Another program changed this vault. Lock it and open it again.",
                severity="error",
            )

        except OSError:
            VaultOperations.restore_vault(old_copy, kp)
            self.notify(
                "The group could not be deleted. Check the vault's folder and try again.",
                severity="error",
            )

    # ── Private methods ──────────────────────────────────────────

    def _content_text(self) -> str:
        """What the group has: "It has 64 entries and 2 subgroups (Social networks, Mail)."."""
        entries = len(self._group.all_entries())
        names = [self._in_one_line(group.name) for group in self._group.sub_groups]

        if not entries and not names:
            return "It is empty."

        text = f"It has {entries} {'entry' if entries == 1 else 'entries'}"
        if names:
            word = "subgroup" if len(names) == 1 else "subgroups"
            text += f" and {len(names)} {word} ({', '.join(names)})"
        return text + "."

    @staticmethod
    def _in_one_line(name: str) -> str:
        return re.sub(r"\s", " ", name)
