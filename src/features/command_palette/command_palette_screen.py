from typing import Callable

from textual.app import ComposeResult
from textual.binding import Binding
from textual.screen import ModalScreen
from textual.widgets import Input, ListView

from shared.components import AppFooter, ItemList, ListRow, Panel, TextInput


class CommandPaletteScreen(ModalScreen):
    """Window to search for a command by name and run it."""

    BINDINGS = [Binding("escape", "dismiss", "Close")]

    DEFAULT_CSS = """
    CommandPaletteScreen {
        align: center top;
        background: $bg-modal-dim 70%;
    }

    CommandPaletteScreen #palette {
        width: 70;
        margin-top: 4;
    }

    CommandPaletteScreen #palette > .panel--body {
        background: $bg-modal;
    }

    CommandPaletteScreen #filter {
        margin-bottom: 1;
    }

    CommandPaletteScreen #commands {
        max-height: 16;
    }
    """

    def compose(self) -> ComposeResult:
        with Panel(title="Commands", subtitle="esc close", accent=True, id="palette"):
            yield TextInput(placeholder="type what you want to do…", id="filter")
            yield ItemList(id="commands")
        yield AppFooter()

    def on_mount(self) -> None:
        self._show_commands("")
        self.app.start_editing(self.query_one("#filter", TextInput))

    def _commands(self) -> list[tuple[str, str, Callable[[], object]]]:
        return [
            ("Change theme", "switch to the next color theme", self._next_theme),
            ("Quit", "close the app", self.app.exit),
        ]

    def _show_commands(self, text: str) -> None:
        command_list = self.query_one("#commands", ItemList)
        command_list.clear()
        for index, (title, detail, _) in enumerate(self._commands()):
            if text.lower() in title.lower():
                command_list.append(ListRow(title, detail, name=str(index)))
        command_list.index = 0

    def on_input_changed(self, event: Input.Changed) -> None:
        self._show_commands(event.value)

    def on_input_submitted(self, event: Input.Submitted) -> None:
        command_list = self.query_one("#commands", ItemList)
        if command_list.highlighted_child is not None:
            self._run(command_list.highlighted_child.name)

    def on_list_view_selected(self, event: ListView.Selected) -> None:
        self._run(event.item.name)

    def _run(self, name: str | None) -> None:
        _, _, run = self._commands()[int(name)]
        self.dismiss()
        run()

    def _next_theme(self) -> None:
        themes = list(self.app.available_themes)
        self.app.theme = themes[(themes.index(self.app.theme) + 1) % len(themes)]
