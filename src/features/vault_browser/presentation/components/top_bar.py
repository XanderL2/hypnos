from textual.app import ComposeResult
from textual.containers import Horizontal
from textual.widgets import Label

from shared.components import TextInput


class TopBar(Horizontal):
    """Dumb component: name of the app, search box and file name of the open vault."""

    DEFAULT_CSS = """
    TopBar {
        height: 3;
    }

    TopBar > Label {
        height: 3;
        content-align: left middle;
    }

    TopBar > #app-name {
        color: $accent;
        text-style: bold;
    }

    TopBar > #search-symbol {
        color: $fg-muted;
        margin: 0 1;
    }

    TopBar > #search {
        width: 1fr;
        background: transparent;
    }

    TopBar > #file-name {
        color: $fg-muted;
        max-width: 30;
        margin-left: 2;
    }
    """

    def __init__(self, app_name: str, file_name: str, **kwargs) -> None:
        super().__init__(**kwargs)
        self._app_name = app_name
        self._file_name = file_name

    def compose(self) -> ComposeResult:
        yield Label(self._app_name, id="app-name", markup=False)
        yield Label("/", id="search-symbol")
        yield TextInput(placeholder="search…", id="search")
        yield Label(self._file_name, id="file-name", markup=False)
