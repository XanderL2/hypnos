from typing import ClassVar

from textual import events
from textual.app import ComposeResult
from textual.binding import Binding, BindingType
from textual.containers import Container, Horizontal, Vertical
from textual.screen import ModalScreen
from textual.widget import Widget
from textual.widgets import Input, Static

from shared.components import AppFooter, Panel, TextInput

# Each title says where its keys work. The window shows three groups in each row.
SHORTCUT_GROUPS = [
    (
        "Navigation",
        [
            ("j k", "Move"),
            ("enter", "Go inside"),
            ("esc", "Leave element"),
            ("gg G", "Top / bottom"),
            ("/", "Search"),
            ("q", "Close / back"),
        ],
    ),
    (
        "Entries",
        [
            ("o", "New entry"),
            ("i", "Edit"),
            ("y", "Copy password"),
            ("Y", "Copy username"),
            ("v", "Show notes"),
            ("V", "Show password"),
            ("^d ^u", "Scroll details"),
            ("dd", "Delete"),
        ],
    ),
    (
        "Groups",
        [
            ("O", "New group"),
            ("r", "Rename"),
            ("dd", "Delete"),
            ("l h", "Open / close"),
        ],
    ),
    (
        "App",
        [
            (":set", "Settings"),
            ("^l", "Lock vault"),
            ("?", "This help"),
            ("q!", "Quit"),
        ],
    ),
    (
        "New / edit entry",
        [
            ("^g", "New password"),
            ("enter", "Save, in a box"),
            ("esc V", "Show password"),
            ("esc :w", "Save"),
        ],
    ),
    (
        "Recycle bin",
        [
            ("0", "Open"),
            ("u", "Restore"),
            ("dd", "Delete forever"),
            ("E", "Empty it"),
        ],
    ),
]


class HelpScreen(ModalScreen):
    """Window with all the keyboard shortcuts, grouped, with a filter on top."""

    AUTO_FOCUS = ""

    BINDINGS: ClassVar[list[BindingType]] = [
        Binding("escape", "dismiss", "Close", key_display="q")
    ]

    DEFAULT_CSS = """
    HelpScreen {
        align: center middle;
        background: $bg-modal-dim 70%;
    }

    HelpScreen #shortcuts {
        width: 100;
    }

    HelpScreen #shortcuts > .panel--body {
        background: $bg-modal;
    }

    HelpScreen #shortcuts > .panel--subtitle {
        background: $bg-modal;
    }

    HelpScreen #filter-row {
        height: auto;
        margin-bottom: 1;
    }

    HelpScreen #filter-label {
        width: 2;
        height: 3;
        content-align: left middle;
        color: $accent;
        text-style: bold;
    }

    HelpScreen #filter {
        width: 1fr;
    }

    HelpScreen #groups {
        layout: grid;
        grid-size: 3;
        grid-rows: auto;
        grid-gutter: 1 2;
        height: auto;
    }

    HelpScreen .group {
        height: auto;
    }

    HelpScreen #no-results {
        display: none;
        color: $fg-muted;
    }

    HelpScreen .group-title {
        color: $fg-secondary;
        text-style: bold;
        border-bottom: solid $line-divider;
    }

    HelpScreen .shortcut {
        height: 1;
    }

    HelpScreen .shortcut-key {
        width: 7;
        color: $accent;
        text-style: bold;
        content-align: center middle;
    }

    HelpScreen .shortcut-text {
        width: 1fr;
        margin-left: 2;
        color: $fg-secondary;
    }

    /* With enough space the rows are separated, and each key looks like a button */
    HelpScreen.-very-tall .group-title { margin-bottom: 1; }
    HelpScreen.-very-tall .shortcut { margin-bottom: 1; }
    HelpScreen.-very-tall .shortcut-key { background: $bg-button; }

    /* Small terminals, like 80x24 */
    HelpScreen.-narrow #shortcuts { width: 100%; }
    HelpScreen.-narrow #groups { grid-gutter: 1 1; }
    HelpScreen.-narrow .shortcut-text { margin-left: 1; }
    HelpScreen.-narrow #shortcuts > .panel--body { padding: 0 1; }
    HelpScreen.-short #shortcuts > .panel--body { padding: 0 1; }
    HelpScreen.-short #filter-row { margin-bottom: 0; }
    """

    def __init__(self) -> None:
        super().__init__()
        self.VERTICAL_BREAKPOINTS = [(0, "-short"), (32, "-tall"), (40, "-very-tall")]

    def compose(self) -> ComposeResult:
        with Panel(
            title="Keyboard shortcuts", subtitle="q close", accent=True, id="shortcuts"
        ):
            with Horizontal(id="filter-row"):
                yield Static("/", id="filter-label")
                yield TextInput(placeholder="filter shortcuts…", id="filter")

            with Container(id="groups"):
                for title, shortcuts in SHORTCUT_GROUPS:
                    with Vertical(classes="group", name=title.lower()):
                        yield Static(title, classes="group-title")
                        for key, text in shortcuts:
                            with Horizontal(
                                classes="shortcut",
                                name=f"{key} {text}".lower(),
                            ):
                                yield Static(key, classes="shortcut-key")
                                yield Static(text, classes="shortcut-text")

            yield Static("No shortcuts found.", id="no-results")

        yield AppFooter()

    def search_input(self) -> TextInput:
        """Search (/) on this screen types in the filter box."""
        return self.query_one("#filter", TextInput)

    def on_input_changed(self, event: Input.Changed) -> None:
        words = event.value.lower().split()
        groups = self.query("#groups .group")
        for group in groups:
            rows = group.query(".shortcut")
            for row in rows:
                row.display = all(self._matches(word, group, row) for word in words)
            group.display = any(row.display for row in rows)
        self.query_one("#no-results").display = not any(g.display for g in groups)

    def _matches(self, word: str, group: Widget, row: Widget) -> bool:
        """One letter is only looked for in the shortcut, or it would find whole groups."""
        if word in (row.name or ""):
            return True
        titles = (group.name or "").split()
        return len(word) > 1 and any(title.startswith(word) for title in titles)

    def on_resize(self, event: events.Resize) -> None:
        """Fewer columns if the texts don't fit."""
        columns = 3 if event.size.width >= 74 else 2 if event.size.width >= 50 else 1
        self.query_one("#groups").styles.grid_size_columns = columns
