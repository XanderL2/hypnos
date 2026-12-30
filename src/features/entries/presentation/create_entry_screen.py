from textual.app import ComposeResult

from core.vault import VaultChangedError, VaultOperations
from features.groups import Group
from shared.components import AppFooter
from shared.errors import FormError

from ..data.entries_operations import EntriesOperations
from ..domain.entries_entities import CreateEntry
from ..domain.entries_errors import EntryError
from .components.entry_form import EntryForm
from .components.entry_window import EntryWindow


class CreateEntryScreen(EntryWindow):
    """Window to create an entry."""

    def __init__(self, root_group: Group, selected_group: Group | None = None) -> None:
        """`selected_group` is the one chosen in "Group" when the window opens."""
        super().__init__()
        self._root_group = root_group
        self._selected_group = selected_group

    def compose(self) -> ComposeResult:
        yield EntryForm(
            "New entry", "Create entry", self._root_group, self._selected_group
        )
        yield AppFooter(status="[b $accent]:w[/] Create")

    # ── Handlers ──────────────────────────────────────────

    def action_save(self) -> None:
        """Runs with the button, `:w` and enter."""
        session = self.app.vault_session

        if session is None or not self.is_active:
            return

        kp = session.kp
        old_copy = None

        try:
            self.query_one(EntryForm).check_data()

            old_copy = VaultOperations.copy_vault(kp)
            EntriesOperations.create_entry(self._get_form_data(), kp)
            VaultOperations.save(session)
            self.app.refresh_vault_session()

            self.notify("Entry created!")
            self.dismiss()

        except (FormError, EntryError) as error:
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
