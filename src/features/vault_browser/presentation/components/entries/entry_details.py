from datetime import date

from textual.app import ComposeResult
from textual.containers import VerticalScroll
from textual.widgets import Label

from features.entries import Entry
from shared.components import Field, PasswordText
from shared.utils import password_strength, printable, visible_text

from .strength_bar import StrengthBar

HIDDEN_PASSWORD = "•" * 16
"""Always the same length, so it doesn't tell how long the password is."""

MAX_NOTES_LENGTH = 400
MAX_NOTES_LINES = 10


class EntryDetails(VerticalScroll, can_focus=False):
    """Dumb component: data of the chosen entry, on the right.

    The password and the notes (they can have recovery codes) are hidden until you ask to see them.
    """

    SCOPED_CSS = False  # `.-short` is a class of the screen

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

    EntryDetails #username, EntryDetails #url, EntryDetails #expires, EntryDetails #notes {
        width: 100%;
    }

    EntryDetails #url {
        color: $accent;
    }

    .-short EntryDetails Field {
        margin-bottom: 0;
    }
    """

    def __init__(self, **kwargs) -> None:
        super().__init__(**kwargs)
        self._entry: Entry | None = None
        self._password_is_visible = False
        self._notes_are_visible = False

    def compose(self) -> ComposeResult:
        yield Label(id="title", markup=False)
        yield Label("no group · i to choose one", id="no-group")
        yield Field("Username", Label(id="username", markup=False))
        with Field("Password", id="password-field"):
            yield PasswordText(id="password")
            yield StrengthBar()
        yield Field("URL", Label(id="url", markup=False))
        yield Field("Expires on", Label(id="expires", markup=False), id="expires-field")
        yield Field("Notes", Label(id="notes", markup=False), id="notes-field")

    def show(self, entry: Entry | None, is_loose: bool = False) -> None:
        self._entry = entry
        self.set_class(entry is None, "-empty")
        self.set_class(entry is not None and is_loose, "-no-group")
        self.scroll_home(animate=False)
        if entry is None:
            self.hide_password_and_notes()
            return

        title = printable(entry.title) or "(no title)"
        self.query_one("#title", Label).update(title)
        self.query_one("#username", Label).update(printable(entry.username) or "—")
        self.query_one("#url", Label).update(printable(entry.url) or "—")
        self.query_one(StrengthBar).level = password_strength(entry.password)
        self.query_one("#notes-field").display = self._has_notes()
        self._update_expiry_date(entry.expires_on)
        self.hide_password_and_notes()

    def toggle_password(self) -> None:
        self._password_is_visible = not self._password_is_visible
        self._update_hidden_texts()

    def toggle_notes(self) -> None:
        self._notes_are_visible = not self._notes_are_visible
        self._update_hidden_texts()

    def hide_password_and_notes(self) -> None:
        self._password_is_visible = False
        self._notes_are_visible = False
        self._update_hidden_texts()

    def _update_expiry_date(self, expires_on: date | None) -> None:
        field = self.query_one("#expires-field", Field)
        field.display = expires_on is not None
        if expires_on is None:
            return

        self.query_one("#expires", Label).update(expires_on.isoformat())
        if expires_on < date.today():
            field.set_hint("✗ expired", "error")
        elif expires_on == date.today():
            field.set_hint("expires today", "error")  # KeePass can save the hour too
        else:
            field.set_hint("")

    # An error report shows the variables: the password and the notes are never in one

    def _update_hidden_texts(self) -> None:
        entry = self._entry
        password_text = self.query_one(PasswordText)
        password_field = self.query_one("#password-field", Field)
        notes_label = self.query_one("#notes", Label)
        notes_field = self.query_one("#notes-field", Field)

        if entry is not None and self._password_is_visible:
            password_text.value = entry.password or "—"
            password_field.set_hint("")
        else:
            is_empty = entry is None or not entry.password
            password_text.value = "—" if is_empty else HIDDEN_PASSWORD
            password_field.set_hint("" if is_empty else "V to see it")

        if self._notes_are_visible:
            notes_label.update(self._start_of_notes())
            notes_field.set_hint("")
        else:
            notes_label.update(HIDDEN_PASSWORD)
            notes_field.set_hint("v to see them")

    def _has_notes(self) -> bool:
        return self._entry is not None and any(map(visible_text, self._entry.notes))

    def _start_of_notes(self) -> str:
        """Without the blank lines around. Very long notes are read in the window to edit."""
        if self._entry is None or not self._has_notes():
            return ""

        lines = self._entry.notes.rstrip().splitlines()
        while lines and not lines[0].strip():
            del lines[: next(i for i, line in enumerate(lines) if line.strip())]

        start = "\n".join(lines[:MAX_NOTES_LINES])[:MAX_NOTES_LENGTH]
        if start == "\n".join(lines):
            return printable(start)
        return f"{printable(start)}…\n(i to see all)"
