from textual import getters
from textual.app import ComposeResult
from textual.containers import Vertical
from textual.widgets import ListView, Static

from core.base_app.base_app import BaseApp
from features.groups import Group
from features.groups.presentation.create_group_screen import CreateGroupScreen
from features.groups.presentation.delete_group_screen import DeleteGroupScreen
from features.groups.presentation.rename_group_screen import RenameGroupScreen
from features.recycle_bin import RecycleBinOperations

from .group_rows import SidebarRow
from .group_tree import GroupTree
from .new_group_button import NewGroupButton
from .recycle_bin_button import RecycleBinButton


class GroupSidebar(Vertical):
    """Smart component, column on the left: everything you can do with the groups.

    It takes the groups from the open session and draws them again when the session changes.
    The shortcuts call these methods while the focus is on the groups:
    `action_new_group` (O), `action_rename_group` (r) and `action_delete` (dd).
    """

    DEFAULT_CSS = """
    GroupSidebar {
        width: 23;
        height: 100%;
    }

    GroupSidebar > GroupTree {
        height: 1fr;
    }

    GroupSidebar > #group-keys {
        height: auto;
        padding: 0 1;
        color: $fg-muted;
    }
    """

    KEY_HINTS = (
        ("esc", "Leave"),
        ("j k", "Move row"),
        ("h l", "Close / open"),
        ("O", "New"),
        ("r", "Rename"),
        ("dd", "Delete"),
        ("?", "Help"),
    )
    """Keys that the footer shows while the focus is here."""

    app = getters.app(BaseApp)

    def compose(self) -> ComposeResult:
        yield GroupTree(self.root_group, id="groups")
        yield NewGroupButton()
        yield RecycleBinButton(self._count_deleted_items())
        yield Static(
            "[b $accent]r[/] rename · [b $accent]dd[/] delete group", id="group-keys"
        )

    def on_mount(self) -> None:
        self.watch(self.app, "vault_session", self._on_session_changed, init=False)

    async def _on_session_changed(self) -> None:
        if self.app.vault_session is not None:
            await self.query_one(GroupTree).show(self.root_group)
            self.query_one(RecycleBinButton).show_count(self._count_deleted_items())

    def on_list_view_highlighted(self, event: ListView.Highlighted) -> None:
        self.query_one(RecycleBinButton).set_class(self.recycle_bin_is_open, "-open")

    @property
    def recycle_bin(self) -> Group | None:
        """None if the vault doesn't have one yet."""
        session = self.app.vault_session
        return RecycleBinOperations.get_recycle_bin(session.kp) if session else None

    @property
    def recycle_bin_is_open(self) -> bool:
        """While it is open, no row is chosen. The rest of the time there is always one."""
        return self.query_one(GroupTree).index is None

    def choose_recycle_bin(self) -> None:
        self.query_one(GroupTree).choose_nothing()

    def _count_deleted_items(self) -> int:
        session = self.app.vault_session
        return len(RecycleBinOperations.get_deleted_items(session.kp)) if session else 0

    @property
    def selected_row(self) -> SidebarRow | None:
        return self.query_one(GroupTree).selected_row

    @property
    def selected_group(self) -> Group | None:
        """The chosen group, or None if the chosen row is "All"."""
        group = self.query_one(GroupTree).selected_group
        if group is None or not self.root_group.has_inside(group):
            return None  # it was deleted, but its row is still there for a moment
        return group

    @property
    def root_group(self) -> Group:
        """The groups to show: without the recycle bin, which has its own button."""
        root = self.app.vault_session.opened_vault.root  # pyright: ignore[reportOptionalMemberAccess]
        recycle_bin = self.recycle_bin
        return root.without(recycle_bin) if recycle_bin else root

    # ── Shortcuts ──────────────────────────────────────────────────────

    def action_new_group(self) -> None:
        self.app.push_screen(CreateGroupScreen(self.root_group, self.selected_group))

    def action_rename_group(self) -> None:
        group = self.selected_group
        if group is None:
            self.notify("Choose a group to rename.", severity="warning")
            return

        parent_group = self.query_one(GroupTree).parent_of_selected_group
        self.app.push_screen(RenameGroupScreen(group, parent_group))

    def action_delete(self) -> None:
        group = self.selected_group
        if group is None:
            self.notify("Choose a group to delete.", severity="warning")
            return

        self.app.push_screen(DeleteGroupScreen(group))
