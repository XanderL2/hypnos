from textual.app import ComposeResult
from textual.containers import Horizontal, Vertical
from textual.widgets import Label, Static

from shared.components import Panel, TallList

from ...domain.recycle_bin_entities import DeletedItem
from .deleted_row import DeletedRow


class DeletedList(Vertical):
    """Dumb component, box in the middle: the deleted items it receives, and how to empty the recycle bin."""

    SCOPED_CSS = False  # `-narrow` is a class of the screen

    DEFAULT_CSS = """
    DeletedList {
        width: 1fr;
        height: 100%;
    }

    DeletedList > Panel {
        height: 100%;
    }

    DeletedList > Panel > .panel--body {
        height: 100%;
        padding: 0;
    }

    DeletedList #deleted-items {
        height: 1fr;
    }

    DeletedList TallList > DeletedRow > .row--line {
        padding: 0 1 0 2;
    }

    DeletedList .deleted--icon {
        width: 2;
        color: $fg-faint;
    }

    DeletedList .deleted--title {
        width: 1fr;
        height: 1;
        margin-right: 1;
        text-wrap: nowrap;
        text-overflow: ellipsis;
    }

    DeletedList .deleted--summary {
        width: 1fr;
        height: 1;
        margin-right: 1;
        color: $fg-muted;
        text-wrap: nowrap;
        text-overflow: ellipsis;
    }

    DeletedList .deleted--date {
        width: auto;
        color: $fg-muted;
    }

    DeletedList DeletedRow.-highlight .deleted--title {
        text-style: bold;
    }

    DeletedList #empty-notice {
        height: auto;
        padding: 0 1 0 2;
        color: $warning;
        background: $warning 10%;

        & > #empty-text { width: 1fr; }
        & > #empty-key { width: auto; margin-left: 1; }
    }

    .-narrow DeletedList {  /* the details already show what is hidden here */
        & .deleted--summary { display: none; }
        & .deleted--date { display: none; }
        & #empty-text { display: none; }
        & #empty-key { width: 1fr; height: 1; margin-left: 0; text-wrap: nowrap; }
    }

    DeletedList #nothing-deleted {
        display: none;
        width: 100%;
        margin-top: 1;
        content-align: center middle;
        color: $fg-muted;
    }

    DeletedList.-empty {
        & #deleted-items { height: 0; }
        & #empty-notice { display: none; }
        & #nothing-deleted { display: block; }
    }
    """

    def compose(self) -> ComposeResult:
        with Panel(title="Recycle bin"):
            yield TallList(id="deleted-items")
            yield Label("The recycle bin is empty.", id="nothing-deleted")
            with Horizontal(id="empty-notice"):
                yield Static("Emptying deletes everything forever.", id="empty-text")
                yield Static("[b]E[/b] empty bin", id="empty-key")

    @property
    def list_view(self) -> TallList:
        return self.query_one("#deleted-items", TallList)

    @property
    def selected_item(self) -> DeletedItem | None:
        row = self.list_view.highlighted_child
        return row.item if isinstance(row, DeletedRow) else None

    async def show(self, items: list[DeletedItem]) -> None:
        """Draw the items again. The selection stays in the same position."""
        self.set_class(not items, "-empty")

        if await self._remove_rows(items):
            return

        position = self.list_view.index or 0
        await self.list_view.clear()
        await self.list_view.extend(DeletedRow(item) for item in items)
        if items:
            self.list_view.index = min(position, len(items) - 1)

    async def _remove_rows(self, items: list[DeletedItem]) -> bool:
        """If the only change is that some items are gone, remove their rows. If not, False.

        Drawing all the rows again is slow, and the keys pressed meanwhile would use other rows.
        """
        ids = {item.content.id for item in items}
        shown = [row.item for row in self.list_view.query(DeletedRow)]
        if not items or [item for item in shown if item.content.id in ids] != items:
            return False

        gone = [i for i, item in enumerate(shown) if item.content.id not in ids]
        if gone:
            await self.list_view.remove_items(gone)
        return True
