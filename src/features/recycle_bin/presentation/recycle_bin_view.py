import asyncio
from collections.abc import Callable

from pykeepass.pykeepass import PyKeePass
from textual import getters
from textual.app import ComposeResult
from textual.containers import Horizontal
from textual.widgets import Button, ListView

from core.base_app.base_app import BaseApp
from core.vault import VaultChangedError, VaultOperations
from features.entries import EntryNotFoundError
from features.groups import Group, GroupNotFoundError
from shared.errors import FormError

from ..data.recycle_bin_operations import RecycleBinOperations
from ..domain.recycle_bin_entities import DeletedItem, RestoreItem
from ..domain.recycle_bin_errors import RecycleBinError
from .components.deleted_details import DeletedDetails
from .components.deleted_list import DeletedList
from .components.deleted_row import summary_of, title_of
from .delete_forever_screen import DeleteForeverScreen


class RecycleBinView(Horizontal):
    """Smart component: everything you can do with the recycle bin.

    It takes the place of the entries in the vault browser while the recycle bin is open,
    and draws everything again when the session changes.
    The shortcuts call these methods while the focus is here:
    `action_restore` (u), `action_delete` (dd) and `action_empty_recycle_bin` (E).
    """

    DEFAULT_CSS = """
    RecycleBinView {
        width: 1fr;
        height: 100%;
    }

    RecycleBinView > DeletedList {
        margin: 0 1;
    }
    """

    KEY_HINTS = (
        ("esc", "Leave"),
        ("j k", "Move row"),
        ("u", "Restore"),
        ("dd", "Delete forever"),
        ("E", "Empty"),
        ("?", "Help"),
    )
    """Keys that the footer shows while the focus is here."""

    app = getters.app(BaseApp)

    def compose(self) -> ComposeResult:
        yield DeletedList()
        yield DeletedDetails(self._root_group(), classes="-empty")

    def __init__(self) -> None:
        super().__init__()
        self._drawing = asyncio.Lock()

    async def on_mount(self) -> None:
        self.display = False  # the vault browser shows it when you open it
        self.watch(self.app, "vault_session", self._on_session_changed, init=False)

    async def _on_session_changed(self) -> None:
        if self.app.vault_session is not None:
            self.query_one(DeletedDetails).show_groups(self._root_group())
            await self.show_items()

    async def show_items(self) -> None:
        """Also when it is opened: a fast `dd` must not find the items of before."""
        async with self._drawing:
            if self.display:  # with many items it is slow
                await self.query_one(DeletedList).show(self._deleted_items())
                self._show_details()

    def enter(self) -> None:
        """Put the focus on the list, ready to move with j/k."""
        self.app.start_editing(self.query_one(DeletedList).list_view)

    # ── Handlers ──────────────────────────────────────────

    def on_list_view_highlighted(self, event: ListView.Highlighted) -> None:
        event.stop()
        self._show_details()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        event.stop()
        if event.button.id == "restore":
            self.action_restore()
        elif event.button.id == "delete-forever":
            self.action_delete()

    def action_restore(self) -> None:
        """Runs with the Restore button and with `u`."""
        form_data = self._get_form_data()
        if form_data is None:
            self.notify("The recycle bin is empty.", severity="warning")
            return

        self._change_vault(
            lambda kp: self._restore(form_data, kp),
            done=f"«{title_of(form_data.item)}» restored!",
        )

    def action_delete(self) -> None:
        """Runs with the Delete forever button and with `dd`."""
        item = self._selected_item
        if item is None:
            self.notify("The recycle bin is empty.", severity="warning")
            return

        self._confirm(
            question=f"Delete «{title_of(item)}» forever?",
            detail=summary_of(item) or "entry",
            change=lambda kp: RecycleBinOperations.delete_forever(item, kp),
            done="Deleted forever!",
        )

    def action_empty_recycle_bin(self) -> None:
        """Runs with `E`."""
        items = self._deleted_items()
        if not items:
            self.notify("The recycle bin is empty.", severity="warning")
            return

        self._confirm(
            question="Empty the recycle bin?",
            detail=f"Deleted items inside: {len(items)}",
            change=RecycleBinOperations.empty_recycle_bin,
            done="The recycle bin is empty now!",
        )

    # ── Private methods ──────────────────────────────────────────

    @property
    def _selected_item(self) -> DeletedItem | None:
        """None if the recycle bin is empty."""
        return self.query_one(DeletedList).selected_item

    def _get_form_data(self) -> RestoreItem | None:
        """None if the recycle bin is empty."""
        item = self._selected_item
        if item is None:
            return None
        self._show_details()  # after a fast `j`, "Restore in" is still for the other item
        return RestoreItem(
            item=item, parent_group=self.query_one(DeletedDetails).parent_group
        )

    def _show_details(self) -> None:
        self.query_one(DeletedDetails).show(self._selected_item)

    def _deleted_items(self) -> list[DeletedItem]:
        session = self.app.vault_session
        return RecycleBinOperations.get_deleted_items(session.kp) if session else []

    def _root_group(self) -> Group:
        """The groups where you can restore: all but the recycle bin."""
        session = self.app.vault_session
        root = session.opened_vault.root  # pyright: ignore[reportOptionalMemberAccess]
        recycle_bin = RecycleBinOperations.get_recycle_bin(session.kp)  # pyright: ignore[reportOptionalMemberAccess]
        return root.without(recycle_bin) if recycle_bin else root

    def _restore(self, form_data: RestoreItem, kp: PyKeePass) -> None:
        content = form_data.item.content
        if isinstance(content, Group) and form_data.parent_group.has_sub_group(
            content.name
        ):
            raise FormError("There is already a group with that name there.")
        RecycleBinOperations.restore(form_data, kp)

    def _confirm(
        self, question: str, detail: str, change: Callable[[PyKeePass], None], done: str
    ) -> None:
        """Ask before a change that can't be undone."""

        def on_close(accepted: bool | None) -> None:
            if accepted:
                self._change_vault(change, done)
            self.call_later(self.enter)

        self.app.push_screen(DeleteForeverScreen(question, detail), on_close)

    def _change_vault(self, change: Callable[[PyKeePass], None], done: str) -> None:
        """Make a change in the vault and save it. If something fails, nothing changes."""
        session = self.app.vault_session
        if session is None:
            return

        kp = session.kp
        old_copy = VaultOperations.copy_vault(kp)

        try:
            change(kp)
            VaultOperations.save(session)
            self.app.refresh_vault_session()
            self.notify(done, markup=False)

        except (FormError, RecycleBinError) as error:
            self.notify(str(error), severity="error")

        except (GroupNotFoundError, EntryNotFoundError):
            self.notify("This doesn't exist anymore.", severity="error")

        except VaultChangedError:
            VaultOperations.restore_vault(old_copy, kp)
            self.notify(
                "Another program changed this vault. Lock it and open it again.",
                severity="error",
            )

        except OSError:
            VaultOperations.restore_vault(old_copy, kp)
            self.notify(
                "The vault could not be saved. Check its folder and try again.",
                severity="error",
            )
