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

from ..domain.entries_entities import Entry
from ..domain.entries_errors import EntryNotFoundError


class DeleteEntryScreen(ModalScreen):
    """Window to confirm that you want to delete an entry."""

    AUTO_FOCUS = "#cancel"  # the safe button, so a quick enter deletes nothing

    BINDINGS: ClassVar[list[BindingType]] = [
        Binding("escape", "dismiss", "Cancel", key_display="q")
    ]

    DEFAULT_CSS = """
    DeleteEntryScreen {
        align: center middle;
        background: $bg-modal-dim 70%;
    }

    DeleteEntryScreen #delete-entry {
        width: 64;
        max-width: 100%;
    }

    DeleteEntryScreen #delete-entry > .panel--body {
        padding: 1 4;
        border: round $error;
        border-title-color: $error;
    }

    DeleteEntryScreen #delete-entry > .panel--body,
    DeleteEntryScreen #delete-entry > .panel--subtitle {
        background: $bg-modal;
    }

    DeleteEntryScreen #question {
        text-style: bold;
        text-wrap: nowrap;
        text-overflow: ellipsis;
    }

    DeleteEntryScreen #username {
        color: $fg-muted;
        text-wrap: nowrap;
        text-overflow: ellipsis;
    }

    DeleteEntryScreen Alert {
        margin: 1 0;
    }

    DeleteEntryScreen #buttons {
        height: auto;
        align-horizontal: right;
    }

    DeleteEntryScreen #cancel {
        margin-right: 2;
    }
    """

    app = getters.app(BaseApp)

    def __init__(self, entry: Entry) -> None:
        super().__init__()
        self._entry = entry

    def compose(self) -> ComposeResult:
        with Panel(title="Delete entry", subtitle="q cancel", id="delete-entry"):
            title = self._in_one_line(self._entry.title) or "(no title)"
            username = self._in_one_line(self._entry.username) or "(no username)"
            yield Static(Content(f"Delete «{title}»?"), id="question")
            yield Static(Content(username), id="username")

            yield Alert(
                "The entry will go to the recycle bin.\n"
                "[$fg-secondary]You can get it back from there until you empty it.[/]",
                tone="warning",
            )

            with Horizontal(id="buttons"):
                yield ActionButton("Cancel", id="cancel")
                yield ActionButton("Delete entry", variant="danger", id="delete")

        yield AppFooter()

    # ── Handlers ──────────────────────────────────────────

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "cancel":
            self.dismiss()
        elif event.button.id == "delete":
            self._delete_entry()

    def _delete_entry(self) -> None:
        """Runs with the Delete button."""

        session = self.app.vault_session

        if session is None or not self.is_active:
            return

        kp = session.kp
        old_copy = VaultOperations.copy_vault(kp)

        try:
            RecycleBinOperations.move_entry_to_recycle_bin(self._entry, kp)
            VaultOperations.save(session)
            self.app.refresh_vault_session()

            self.notify("Entry moved to the recycle bin!")
            self.dismiss()

        except RecycleBinError as error:
            self.notify(str(error), severity="error")

        except EntryNotFoundError:
            self.notify("This entry doesn't exist anymore.", severity="error")

        except VaultChangedError:
            VaultOperations.restore_vault(old_copy, kp)
            self.notify(
                "Another program changed this vault. Lock it and open it again.",
                severity="error",
            )

        except OSError:
            VaultOperations.restore_vault(old_copy, kp)
            self.notify(
                "The entry could not be deleted. Check the vault's folder and try again.",
                severity="error",
            )

    @staticmethod
    def _in_one_line(text: str) -> str:
        return re.sub(r"\s", " ", text)
