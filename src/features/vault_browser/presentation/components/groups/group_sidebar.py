from textual import getters
from textual.app import ComposeResult
from textual.containers import Vertical
from textual.widgets import Static

from core.base_app.base_app import BaseApp
from features.groups import Group
from features.groups.presentation.create_group_screen import CreateGroupScreen
from features.groups.presentation.delete_group_screen import DeleteGroupScreen
from features.groups.presentation.rename_group_screen import RenameGroupScreen

from .group_rows import SidebarRow
from .group_tree import GroupTree
from .new_group_button import NewGroupButton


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
        yield GroupTree(self._root_group, id="groups")
        yield NewGroupButton()
        yield Static(
            "[b $accent]r[/] rename · [b $accent]dd[/] delete group", id="group-keys"
        )

    def on_mount(self) -> None:
        self.watch(self.app, "vault_session", self._on_session_changed, init=False)

    async def _on_session_changed(self) -> None:
        if self.app.vault_session is not None:
            await self.query_one(GroupTree).show(self._root_group)

    @property
    def selected_row(self) -> SidebarRow | None:
        return self.query_one(GroupTree).selected_row

    @property
    def selected_group(self) -> Group | None:
        """The chosen group, or None if the chosen row is "All"."""
        return self.query_one(GroupTree).selected_group

    @property
    def _root_group(self) -> Group:
        return self.app.vault_session.opened_vault.root  # pyright: ignore[reportOptionalMemberAccess]

    # ── Shortcuts ──────────────────────────────────────────────────────

    def action_new_group(self) -> None:
        self.app.push_screen(CreateGroupScreen(self._root_group, self.selected_group))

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
