from typing import ClassVar

from textual.app import ComposeResult
from textual.binding import Binding, BindingType
from textual.containers import Horizontal, Vertical
from textual.screen import ModalScreen
from textual.widgets import Input, Static

from shared.components import AppFooter, Panel, TextInput

SHORTCUT_GROUPS = [
    (
        "Navigation",
        [
            ("j k", "Move focus"),
            ("enter", "Go inside"),
            ("esc", "Leave element"),
            ("gg G", "Top / bottom"),
            ("/", "Search"),
            ("q", "Close / back"),
            ("?", "This help"),
        ],
    ),
    (
        "Entries",
        [
            ("o", "New entry"),
            ("i", "Edit"),
            ("y", "Copy password"),
            ("Y", "Copy username"),
            ("v", "Show / hide"),
            ("dd", "Delete"),
        ],
    ),
    (
        "Vault & tools",
        [
            ("^g", "Generator"),
            ("a", "Audit"),
            ("O", "New group"),
            ("r", "Rename group"),
            ("0", "Recycle bin"),
            (":w", "Save"),
            ("^l", "Lock"),
            (":set", "Settings"),
            ("q!", "Quit"),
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
        height: auto;
    }

    HelpScreen .group {
        width: 1fr;
        height: auto;
        margin-right: 2;
    }

    HelpScreen .group:last-of-type {
        margin-right: 0;
    }

    HelpScreen .group-title {
        color: $fg-secondary;
        text-style: bold;
        border-bottom: solid $line-divider;
        margin-bottom: 1;
    }

    HelpScreen .shortcut {
        height: 1;
        margin-bottom: 1;
    }

    HelpScreen .shortcut-key {
        width: 7;
        background: $bg-button;
        color: $accent;
        text-style: bold;
        content-align: center middle;
    }

    HelpScreen .shortcut-text {
        width: 1fr;
        margin-left: 2;
        color: $fg-secondary;
    }

    /* Small terminals, like 80x24 */
    HelpScreen.-narrow #shortcuts { width: 100%; }
    HelpScreen.-narrow .group { margin-right: 1; }
    HelpScreen.-narrow .shortcut-text { margin-left: 1; }
    HelpScreen.-narrow #shortcuts > .panel--body { padding: 0 1; }
    HelpScreen.-short #shortcuts > .panel--body { padding: 0 1; }
    HelpScreen.-short #filter-row { margin-bottom: 0; }
    HelpScreen.-short .group-title { margin-bottom: 0; }
    HelpScreen.-short .shortcut { margin-bottom: 0; }
    """

    def compose(self) -> ComposeResult:
        with Panel(
            title="Keyboard shortcuts", subtitle="q close", accent=True, id="shortcuts"
        ):
            with Horizontal(id="filter-row"):
                yield Static("/", id="filter-label")
                yield TextInput(placeholder="filter shortcuts…", id="filter")

            with Horizontal(id="groups"):
                for title, shortcuts in SHORTCUT_GROUPS:
                    with Vertical(classes="group"):
                        yield Static(title, classes="group-title")
                        for key, text in shortcuts:
                            with Horizontal(
                                classes="shortcut", name=f"{key} {text}".lower()
                            ):
                                yield Static(key, classes="shortcut-key")
                                yield Static(text, classes="shortcut-text")

        yield AppFooter()

    def search_input(self) -> TextInput:
        """Search (/) on this screen types in the filter box."""
        return self.query_one("#filter", TextInput)

    def on_input_changed(self, event: Input.Changed) -> None:
        text = event.value.lower()
        for row in self.query(".shortcut"):
            row.display = text in (row.name or "")
