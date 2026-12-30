from textual.app import ComposeResult
from textual.containers import VerticalScroll
from textual.widgets import Label

from features.entries import Entry
from shared.components import Field, PasswordText
from shared.utils import password_strength

from .strength_bar import StrengthBar

HIDDEN_PASSWORD = "•" * 16
"""Always the same length, so it doesn't tell how long the password is."""


class EntryDetails(VerticalScroll, can_focus=False):
    """Dumb component: data of the chosen entry, on the right. The password is hidden until you ask to see it."""

    DEFAULT_CSS = """
    EntryDetails {
        width: 37;
        height: 100%;
        padding: 1 0 0 1;
        scrollbar-size-vertical: 1;
    }

    EntryDetails.-empty > * {
        display: none;
    }

    EntryDetails #title {
        width: 100%;
        text-style: bold;
        margin-bottom: 1;
    }

    EntryDetails #no-group {
        display: none;
        margin-bottom: 1;
        color: $warning;
    }

    EntryDetails.-no-group #title {
        margin-bottom: 0;
    }

    EntryDetails.-no-group #no-group {
        display: block;
    }

    EntryDetails #username, EntryDetails #url {
        width: 100%;
    }

    EntryDetails #url {
        color: $accent;
    }
    """

    def __init__(self, **kwargs) -> None:
        super().__init__(**kwargs)
        self._entry: Entry | None = None
        self._password_is_visible = False

    def compose(self) -> ComposeResult:
        yield Label(id="title", markup=False)
        yield Label("no group · i to choose one", id="no-group")
        yield Field("Username", Label(id="username", markup=False))
        with Field("Password"):
            yield PasswordText(id="password")
            yield StrengthBar()
        yield Field("URL", Label(id="url", markup=False))

    def show(self, entry: Entry | None, is_loose: bool = False) -> None:
        self._entry = entry
        self._password_is_visible = False
        self.set_class(entry is None, "-empty")
        self.set_class(entry is not None and is_loose, "-no-group")
        if entry is None:
            return

        self.query_one("#title", Label).update(entry.title or "(no title)")
        self.query_one("#username", Label).update(entry.username or "—")
        self.query_one("#url", Label).update(entry.url or "—")
        self.query_one(StrengthBar).level = password_strength(entry.password)
        self._update_password()

    def toggle_password_visibility(self) -> None:
        self._password_is_visible = not self._password_is_visible
        self._update_password()

    def _update_password(self) -> None:
        password = self._entry.password if self._entry else ""
        if password and not self._password_is_visible:
            password = HIDDEN_PASSWORD
        self.query_one(PasswordText).value = password or "—"
