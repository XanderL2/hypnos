from textual import events
from textual.widgets import TextArea

from ..own_keys import run_own_key


class TextBox(TextArea):
    """Text box with several lines, with the look of `TextInput`. The text is in `text`.

    In an app with vim-style keys, you can only type after pressing enter on it.
    """

    DEFAULT_CSS = """
    TextBox {
        height: 4;
        background: $bg-deepest;
        border: solid $line-border;
        padding: 0 1;
        scrollbar-size-vertical: 1;

        &:focus {
            border: solid $accent;
            background-tint: transparent;
        }
        & .text-area--placeholder {
            color: $text-disabled;
        }
    }
    """

    def __init__(self, text: str = "", **kwargs) -> None:
        super().__init__(text, show_cursor=False, highlight_cursor_line=False, **kwargs)

    def on_mount(self) -> None:
        self.screen.bindings_updated_signal.subscribe(self, self._on_mode_changed)

    def on_unmount(self) -> None:
        self.screen.bindings_updated_signal.unsubscribe(self)
        # Textual keeps it in the app until the theme changes, with its text inside
        watchers = getattr(self.app, "__watchers", {}).get("theme", [])
        watchers[:] = [watcher for watcher in watchers if watcher[0] is not self]

    @property
    def read_only(self) -> bool:  # pyright: ignore[reportIncompatibleVariableOverride]
        """While you are not inside, it doesn't take the keys or show the cursor."""
        is_editing = getattr(self.app, "is_editing", None)
        return is_editing is not None and not (self.has_focus and is_editing())

    def check_action(self, action: str, parameters: tuple[object, ...]) -> bool | None:
        if action in ("undo", "redo") and self.read_only:
            return False
        return super().check_action(action, parameters)

    async def on_key(self, event: events.Key) -> None:
        await run_own_key(self, event)

    def _on_mode_changed(self, _) -> None:
        """Draw it again, with the cursor or without it."""
        self.notify_style_update()
        self.refresh()
