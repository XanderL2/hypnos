from textual.app import ComposeResult
from textual.containers import Vertical
from textual.widgets import Static

from core.app_data import RecentVault
from shared.components import ItemList, ListRow, Panel
from shared.utils import short_path


class RecentVaults(Vertical):
    """ "Recent" box with the vaults opened before. Picking one sends a `ListView.Selected` with its path as the row name."""

    DEFAULT_CSS = """
    RecentVaults {
        width: 50;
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

    RecentVaults ListRow > Static {
        text-wrap: nowrap;
        text-overflow: ellipsis;
    }

    RecentVaults #no-recent {
        width: 100%;
        height: 100%;
        content-align: center middle;
        text-align: center;
        color: $fg-muted;
    }
    """

    def __init__(self, recent_vaults: list[RecentVault], **kwargs) -> None:
        super().__init__(**kwargs)
        self._recent_vaults = recent_vaults

    def compose(self) -> ComposeResult:
        with Panel(title="Recent", id="recent-panel"):
            if self._recent_vaults:
                yield ItemList(*self._rows(), id="recent")
            else:
                yield Static(
                    "No recent vaults.\nThe vaults you open will be here.",
                    id="no-recent",
                )

    def _rows(self) -> list[ListRow]:
        rows = []
        for recent_vault in self._recent_vaults:
            path = recent_vault.path
            rows.append(
                ListRow(path.name, self._detail(recent_vault), name=short_path(path))
            )
        return rows

    def _detail(self, recent_vault: RecentVault) -> str:
        """Gray line below the name: folder, last time opened and entries (only what is known)."""
        parts = [short_path(recent_vault.path.parent)]
        if recent_vault.last_opened is not None:
            parts.append(recent_vault.last_opened.strftime("%d %b %H:%M"))
        if recent_vault.entries is not None:
            parts.append(f"{recent_vault.entries} entries")
        return " · ".join(parts)
