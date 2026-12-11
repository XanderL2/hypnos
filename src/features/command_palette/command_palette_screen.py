from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical
from textual.screen import ModalScreen
from textual.widgets import Input, Static

from shared.components import AppFooter, Panel, TextInput

SHORTCUT_GROUPS = [
    ("Navigation", [
        ("j k", "Move focus"),
        ("enter", "Enter: type, list…"),
        ("esc", "Leave element"),
        ("gg G", "Top / bottom"),
        ("/", "Search"),
        ("q", "Close / back"),
        ("?", "This help"),
    ]),
    ("Entries", [
        ("o", "New entry"),
        ("i", "Edit"),
        ("y", "Copy password"),
        ("Y", "Copy username"),
        ("v", "Show / hide"),
        ("f", "Favorite"),
        ("dd", "Delete"),
    ]),
    ("Vault & tools", [
        ("^g", "Generator"),
        ("a", "Audit"),
        ("O", "New group"),
        (":w", "Save"),
        ("^l", "Lock"),
        (":set", "Settings"),
        ("q!", "Quit"),
    ]),
]


class CommandPaletteScreen(ModalScreen):
    """Window with all the keyboard shortcuts, grouped, with a filter on top."""

    AUTO_FOCUS = ""

    BINDINGS = [
        Binding("slash", "filter", "Filter"),
        Binding("q", "dismiss", "Close"),
        Binding("escape", "dismiss", "Close", show=False),
    ]

    DEFAULT_CSS = """
    CommandPaletteScreen {
        align: center middle;
        background: $bg-modal-dim 70%;
    }

    CommandPaletteScreen #shortcuts {
        width: 100;
    }

    CommandPaletteScreen #shortcuts > .panel--body {
        background: $bg-modal;
    }

    CommandPaletteScreen #shortcuts > .panel--subtitle {
        background: $bg-modal;
    }

    CommandPaletteScreen #filter-row {
        height: auto;
        margin-bottom: 1;
    }

    CommandPaletteScreen #filter-label {
        width: 2;
        height: 3;
        content-align: left middle;
        color: $accent;
        text-style: bold;
    }

    CommandPaletteScreen #filter {
        width: 1fr;
    }

    CommandPaletteScreen #groups {
        height: auto;
    }

    CommandPaletteScreen .group {
        width: 1fr;
        height: auto;
        margin-right: 2;
    }

    CommandPaletteScreen .group:last-of-type {
        margin-right: 0;
    }

    CommandPaletteScreen .group-title {
        color: $fg-secondary;
        text-style: bold;
        border-bottom: solid $line-divider;
        margin-bottom: 1;
    }

    CommandPaletteScreen .shortcut {
        height: 1;
        margin-bottom: 1;
    }

    CommandPaletteScreen .shortcut-key {
        width: 7;
        background: $bg-button;
        color: $accent;
        text-style: bold;
        content-align: center middle;
    }

    CommandPaletteScreen .shortcut-text {
        width: 1fr;
        margin-left: 2;
        color: $fg-secondary;
    }

    CommandPaletteScreen #tip {
        padding: 1 2;
        background: $bg;
        color: $fg-secondary;
    }
    """

    def compose(self) -> ComposeResult:
        with Panel(title="Keyboard shortcuts", subtitle="q close", accent=True, id="shortcuts"):
            with Horizontal(id="filter-row"):
                yield Static("/", id="filter-label")
                yield TextInput(placeholder="filter shortcuts…", id="filter")

            with Horizontal(id="groups"):
                for title, shortcuts in SHORTCUT_GROUPS:
                    with Vertical(classes="group"):
                        yield Static(title, classes="group-title")
                        for key, text in shortcuts:
                            with Horizontal(classes="shortcut", name=f"{key} {text}".lower()):
                                yield Static(key, classes="shortcut-key")
                                yield Static(text, classes="shortcut-text")

            yield Static(
                "[b $bg on $accent] P [/]  Command palette: type what you want to do, "
                "e.g. [$fg]«generate username»[/] or [$fg]«audit»[/].",
                id="tip",
            )
        yield AppFooter(pinned=("dismiss", "open_palette"))

    def action_filter(self) -> None:
        self.app.start_editing(self.query_one("#filter", TextInput))

    def on_input_changed(self, event: Input.Changed) -> None:
        text = event.value.lower()
        for row in self.query(".shortcut"):
            row.display = text in row.name
