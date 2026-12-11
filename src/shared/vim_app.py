from textual.app import App
from textual.binding import Binding
from textual.widget import Widget
from textual.widgets import Input, ListView, Select


class VimApp(App):
    """App you can move through with the keyboard, like in vim.

    Normal mode: j/k move the focus, enter goes inside the focused element.
    Inside an element: keys go to it (type, move in a list...), esc goes back out.
    While you are inside, the screen has the `-inside` class, so components can look different.
    """

    ENABLE_COMMAND_PALETTE = False

    BINDINGS = [
        Binding("enter", "enter_item", "Enter", key_display="enter", priority=True),
        Binding("j", "focus_next_item", "Move focus", key_display="j k", priority=True),
        Binding("k", "focus_previous_item", "Move focus", show=False, priority=True),
        Binding("escape", "leave_item", "Leave", priority=True),
        Binding("q", "quit", "Quit", priority=True),
    ]

    NORMAL_MODE_ACTIONS = {"focus_next_item", "focus_previous_item", "enter_item", "quit"}
    """Actions that only work in normal mode. Add yours here (for example single-letter shortcuts)."""

    def __init__(self) -> None:
        super().__init__()
        self._editing: Widget | None = None

    def start_editing(self, widget: Widget) -> None:
        """Focus a widget and go inside it, as if you had pressed enter on it."""
        widget.focus()
        self._editing = widget
        self._update_mode()

    def check_action(self, action: str, parameters: tuple[object, ...]) -> bool | None:
        if action == "leave_item":
            return self.is_editing() and not self._open_dropdown()
        if action in self.NORMAL_MODE_ACTIONS and self.is_editing():
            return False
        if action == "enter_item":
            return isinstance(self.focused, (Input, ListView, Select))
        if action == "quit" and self.screen.is_modal:
            return False
        return True

    def action_focus_next_item(self) -> None:
        self.screen.focus_next()

    def action_focus_previous_item(self) -> None:
        self.screen.focus_previous()

    def action_enter_item(self) -> None:
        if isinstance(self.focused, Select):
            self.focused.action_show_overlay()
        else:
            self._editing = self.focused
        self._update_mode()

    def action_leave_item(self) -> None:
        self._editing = None
        self._update_mode()

    def on_descendant_focus(self) -> None:
        self._update_mode()

    def _update_mode(self) -> None:
        def update() -> None:
            self.screen.set_class(self.is_editing(), "-inside")
            self.screen.refresh_bindings()

        self.call_after_refresh(update)

    def is_editing(self) -> bool:
        """True while you are inside an element (typing, moving in a list...)."""
        if self._open_dropdown():
            return True
        focused = self.focused
        if focused is None or self._editing is None:
            return False
        return focused is self._editing or self._editing in focused.ancestors

    def _open_dropdown(self) -> bool:
        focused = self.focused
        while focused is not None:
            if isinstance(focused, Select):
                return focused.expanded
            focused = focused.parent
        return False
