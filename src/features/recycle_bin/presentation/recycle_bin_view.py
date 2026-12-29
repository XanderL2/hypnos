from dataclasses import replace

from textual import getters
from textual.app import ComposeResult
from textual.containers import Horizontal
from textual.widgets import Button, ListView

from core.base_app.base_app import BaseApp
from features.groups import Group, GroupOperations

from ..domain.recycle_bin_entities import DeletedItem, RestoreItem
from .components.deleted_details import DeletedDetails
from .components.deleted_list import DeletedList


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

    async def on_mount(self) -> None:
        self.watch(self.app, "vault_session", self._on_session_changed, init=False)
        await self._show_items()

    async def _on_session_changed(self) -> None:
        if self.app.vault_session is not None:
            self.query_one(DeletedDetails).show_groups(self._root_group())
            await self._show_items()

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
        # TODO: your logic here, with the data of `self._get_form_data()`

    def action_delete(self) -> None:
        """Runs with the Delete forever button and with `dd`."""
        # TODO: your logic here, with `self._selected_item`

    def action_empty_recycle_bin(self) -> None:
        """Runs with `E`."""
        # TODO: your logic here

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
        return RestoreItem(
            item=item, parent_group=self.query_one(DeletedDetails).parent_group
        )

    async def _show_items(self) -> None:
        await self.query_one(DeletedList).show(self._deleted_items())
        self._show_details()

    def _show_details(self) -> None:
        self.query_one(DeletedDetails).show(self._selected_item)

    def _deleted_items(self) -> list[DeletedItem]:
        """What is directly inside the recycle bin: first the groups, then the entries."""
        recycle_bin = self._recycle_bin()
        if recycle_bin is None:
            return []
        # TODO: fill `deleted_at`, the date is only in `kp`
        contents = [*recycle_bin.sub_groups, *recycle_bin.entries]
        return [DeletedItem(content) for content in contents]

    def _recycle_bin(self) -> Group | None:
        """None if the vault doesn't have one yet."""
        session = self.app.vault_session
        return GroupOperations.get_recycle_bin(session.kp) if session else None

    def _root_group(self) -> Group:
        """The groups where you can restore: all but the recycle bin."""
        root = self.app.vault_session.opened_vault.root  # pyright: ignore[reportOptionalMemberAccess]
        recycle_bin = self._recycle_bin()
        return self._without(root, recycle_bin) if recycle_bin else root

    def _without(self, group: Group, removed: Group) -> Group:
        """A copy of the group without `removed`, that can be at any level."""
        return replace(
            group,
            sub_groups=[
                self._without(sub_group, removed)
                for sub_group in group.sub_groups
                if sub_group.id != removed.id
            ],
        )
