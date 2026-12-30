from textual.app import ComposeResult
from textual.containers import Horizontal, VerticalScroll
from textual.content import Content
from textual.widgets import Label

from features.entries import Entry
from features.groups import Group
from shared.components import ActionButton, Dropdown, Field
from shared.utils import time_ago

from ...domain.recycle_bin_entities import DeletedItem
from .deleted_row import summary_of, title_of


class DeletedDetails(VerticalScroll, can_focus=False):
    """Dumb component, on the right: the chosen deleted item, where to restore it and its buttons."""

    DEFAULT_CSS = """
    DeletedDetails {
        width: 37;
        height: 100%;
        padding: 1 0 0 1;
        scrollbar-size-vertical: 1;
    }

    DeletedDetails.-empty > * {
        display: none;
    }

    DeletedDetails #deleted-title {
        width: 100%;
        text-style: bold;
    }

    DeletedDetails #deleted-summary {
        width: 100%;
        margin-bottom: 1;
        color: $fg-muted;
    }

    DeletedDetails #deleted-buttons {
        height: auto;
    }

    DeletedDetails #restore {
        margin-right: 1;
        padding: 0 1;
        border: inner $accent;  /* half a line above and below */

        &:hover { border: inner $accent-hover; }
        &:focus { border: inner $accent-light; text-style: bold; }
    }

    DeletedDetails #delete-forever {
        padding: 0 1;
        color: $error;
        background: transparent;
        border: solid $error 40%;

        &:hover { background: transparent; border: solid $error; }
        &:focus {
            color: $bg;
            background: $error;
            border: inner $error;
            text-style: bold;
        }
    }
    """

    def __init__(self, root_group: Group, **kwargs) -> None:
        super().__init__(**kwargs)
        self._root_group = root_group
        self._groups_by_id = {root_group.id: root_group}
        self._is_for_entry = False
        self._last_chosen: dict[bool, object] = {}  # one for entries, one for groups

    def compose(self) -> ComposeResult:
        yield Label(id="deleted-title", markup=False)
        yield Label(id="deleted-summary", markup=False)
        yield Field("Deleted", Label(id="deleted-date"))
        yield Field(
            "Restore in",
            Dropdown(
                self._options(),
                value=self._root_group.id,
                allow_blank=False,
                id="restore-in",
            ),
        )
        with Horizontal(id="deleted-buttons"):
            yield ActionButton("Restore", variant="primary", id="restore")
            yield ActionButton("Delete forever", variant="danger", id="delete-forever")

    @property
    def parent_group(self) -> Group:
        """The group chosen in "Restore in"."""
        return self._groups_by_id[self.query_one("#restore-in", Dropdown).value]  # pyright: ignore[reportArgumentType]

    def show(self, item: DeletedItem | None) -> None:
        self.set_class(item is None, "-empty")
        if item is None:
            return

        is_entry = isinstance(item.content, Entry)
        if is_entry != self._is_for_entry:
            dropdown = self.query_one("#restore-in", Dropdown)
            self._last_chosen[self._is_for_entry] = dropdown.value
            self._is_for_entry = is_entry
            self._update_groups(chosen_id=self._last_chosen.get(is_entry))

        self.query_one("#deleted-title", Label).update(title_of(item))
        self.query_one("#deleted-summary", Label).update(summary_of(item) or "—")
        self.query_one("#deleted-date", Label).update(time_ago(item.deleted_at))

    def show_groups(self, root_group: Group) -> None:
        """Change the groups of "Restore in". Keeps the chosen one if it still exists."""
        self._root_group = root_group
        self._update_groups(chosen_id=self.query_one("#restore-in", Dropdown).value)

    def _update_groups(self, chosen_id: object) -> None:
        dropdown = self.query_one("#restore-in", Dropdown)
        options = self._options()
        ids = [id for _, id in options]
        with self.prevent(Dropdown.Changed):
            dropdown.set_options(options)
            dropdown.value = chosen_id if chosen_id in ids else ids[0]

    def _options(self) -> list[tuple[Content, object]]:
        """The main level is not for the entries, unless there are no groups."""
        self._groups_by_id = {self._root_group.id: self._root_group}
        options = self._group_options(self._root_group)
        if self._is_for_entry and options:
            return options
        return [(Content("Main level"), self._root_group.id), *options]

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
