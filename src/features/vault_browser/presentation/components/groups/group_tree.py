from typing import ClassVar
from uuid import UUID

from textual.binding import Binding, BindingType

from features.groups import Group
from shared.components import TallList

from .group_rows import GroupRow, SidebarRow


class GroupTree(TallList):
    """Dumb component: draws "All" and the groups inside the root group it receives.

    The groups inside another one only have a row while that group is open (`l` / `h`).
    """

    BINDINGS: ClassVar[list[BindingType]] = [
        Binding("l", "open_group", "Open", show=False, priority=True),
        Binding("h", "close_group", "Close", show=False, priority=True),
    ]

    DEFAULT_CSS = """
    GroupTree SidebarRow {
        color: $fg-secondary;

        & > .row--line { border-left: outer transparent; }
        &.-highlight > .row--line { border-left: outer $accent; }
        &.-highlight .group--name { text-style: bold; }
    }

    GroupTree .group--prefix {
        width: auto;
        color: $fg-dim;
    }

    GroupTree .group--name {
        width: 1fr;
        height: 1;
        text-wrap: nowrap;
        text-overflow: ellipsis;
    }

    GroupTree .group--count {
        color: $fg-muted;
        margin-left: 1;
    }
    """

    def __init__(self, root_group: Group, **kwargs) -> None:
        """Starts with the first group selected and open."""
        self._root_group = root_group
        self._last_group: Group | None = None  # the chosen one before `choose_nothing`
        first_group = {group.id for group in root_group.sub_groups[:1]}
        rows = self._build_rows(open_ids=first_group)
        super().__init__(*rows, initial_index=min(1, len(rows) - 1), **kwargs)

    @property
    def selected_row(self) -> SidebarRow | None:
        row = self.highlighted_child
        return row if isinstance(row, SidebarRow) else None

    @property
    def selected_group(self) -> Group | None:
        """The chosen group, or None if the chosen row is "All"."""
        row = self.highlighted_child
        return row.group if isinstance(row, GroupRow) else None

    @property
    def parent_of_selected_group(self) -> Group:
        """The group that has the chosen one inside. For a main group, the root one."""
        row = self.highlighted_child
        if isinstance(row, GroupRow):
            rows_above = self.children[: self.children.index(row)]
            for other in reversed(rows_above):
                if isinstance(other, GroupRow) and other.depth < row.depth:
                    return other.group
        return self._root_group

    def choose_nothing(self) -> None:
        """Until the focus comes back: then the last group is chosen again."""
        if self.index is not None:
            self._last_group = self.selected_group
        self.index = None

    def watch_has_focus(self, has_focus: bool) -> None:
        if has_focus and self.index is None:  # without a row, the focus can't be seen
            rows = list(self.query(SidebarRow))
            self.index = self._position_of(self._last_group, rows)
        super().watch_has_focus(has_focus)

    async def show(self, root_group: Group) -> None:
        """Draw the groups again. Keeps the open ones and the selected one, and shows the new ones."""
        nothing_selected = self.index is None
        groups_to_select = [self.selected_group, *self._groups_near_selected()]
        open_ids = {row.group.id for row in self.query(GroupRow) if row.is_open}
        open_ids |= self._parents_of_new_groups(
            root_group.sub_groups, old_ids=self._ids(self._root_group.sub_groups)
        )

        self._root_group = root_group
        rows = self._build_rows(open_ids)

        await self.clear()
        await self.extend(rows)
        if nothing_selected:
            return
        positions = [self._position_of(group, rows) for group in groups_to_select]
        self.index = None  # the focus could choose an old row while they were drawn
        self.index = next((position for position in positions if position), 0)

    def _groups_near_selected(self) -> list[Group]:
        """Where to go if the selected group is deleted: the next ones, the previous ones or the parent."""
        group, parent = self.selected_group, self.parent_of_selected_group
        if group is None:
            return []
        position = parent.sub_groups.index(group)
        previous = reversed(parent.sub_groups[:position])
        return [*parent.sub_groups[position + 1 :], *previous, parent]

    # ── Open and close ─────────────────────────────────────────────────

    async def action_open_group(self) -> None:
        row = self.highlighted_child
        if not isinstance(row, GroupRow) or row.is_open or not row.group.sub_groups:
            return

        row.set_open(True)
        sub_rows = [GroupRow(group, row.depth + 1) for group in row.group.sub_groups]
        await self.mount(*sub_rows, after=row)
        self._paint_edges()

    async def action_close_group(self) -> None:
        row = self.highlighted_child
        if not isinstance(row, GroupRow) or not row.is_open:
            return

        row.set_open(False)
        await self.remove_children(self._rows_inside(row))
        self._paint_edges()

    def _rows_inside(self, row: GroupRow) -> list[GroupRow]:
        """The rows below a group that belong to it: the ones with more depth."""
        rows = []
        for other in list(self.query(SidebarRow))[self.children.index(row) + 1 :]:
            if not isinstance(other, GroupRow) or other.depth <= row.depth:
                break
            rows.append(other)
        return rows

    # ── Rows ───────────────────────────────────────────────────────────

    def _build_rows(self, open_ids: set[UUID]) -> list[SidebarRow]:
        return [
            SidebarRow("All", self._root_group.all_entries()),
            *self._group_rows(self._root_group.sub_groups, open_ids),
        ]

    def _group_rows(
        self, groups: list[Group], open_ids: set[UUID], depth: int = 0
    ) -> list[GroupRow]:
        """One row per group, and below it the groups inside if it is open."""
        rows = []
        for group in groups:
            is_open = group.id in open_ids and bool(group.sub_groups)
            rows.append(GroupRow(group, depth, is_open))
            if is_open:
                rows.extend(self._group_rows(group.sub_groups, open_ids, depth + 1))
        return rows

    def _position_of(self, group: Group | None, rows: list[SidebarRow]) -> int:
        """Position of the row of a group. If it isn't there, the first one ("All")."""
        for position, row in enumerate(rows):
            if group and isinstance(row, GroupRow) and row.group.id == group.id:
                return position
        return 0

    def _ids(self, groups: list[Group]) -> set[UUID]:
        """Ids of the groups and of all the groups inside them."""
        ids = {group.id for group in groups}
        for group in groups:
            ids |= self._ids(group.sub_groups)
        return ids

    def _parents_of_new_groups(
        self, groups: list[Group], old_ids: set[UUID]
    ) -> set[UUID]:
        """Ids of the groups that have a new group inside, at any level."""
        parents = set()
        for group in groups:
            if self._ids(group.sub_groups) - old_ids:
                parents.add(group.id)
                parents |= self._parents_of_new_groups(group.sub_groups, old_ids)
        return parents
