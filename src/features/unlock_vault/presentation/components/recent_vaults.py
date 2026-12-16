from textual.app import ComposeResult
from textual.containers import Vertical

from shared.components import ItemList, ListRow, Panel


class RecentVaults(Vertical):
    """"Recent" box with the vaults opened before. Picking one sends a `ListView.Selected` with its path as the row name."""

    DEFAULT_CSS = """
    RecentVaults {
        width: 44;
        height: 100%;
        margin-left: 3;
    }

    RecentVaults #recent-panel {
        height: 100%;
    }

    RecentVaults #recent-panel > .panel--body {
        height: 100%;
        padding: 1;
    }
    """

    def __init__(self, recent_vaults: list[tuple[str, str]], **kwargs) -> None:
        super().__init__(**kwargs)
        self._recent_vaults = recent_vaults

    def compose(self) -> ComposeResult:
        with Panel(title="Recent", id="recent-panel"):
            yield ItemList(*self._rows(), id="recent")

    def _rows(self) -> list[ListRow]:
        rows = []
        for path, detail in self._recent_vaults:
            folder, file_name = path.rsplit("/", 1)
            rows.append(ListRow(file_name, f"{folder} · {detail}", name=path))
        return rows
