from rich.highlighter import Highlighter
from rich.text import Text
from textual.widget import Widget

from .text_input import TextInput


class _PasswordColors(Highlighter):
    """Digits and symbols in other colors, like in `PasswordText`."""

    def __init__(self, widget: Widget) -> None:
        self._widget = widget

    def highlight(self, text: Text) -> None:
        colors = self._widget.app.theme_variables
        for position, char in enumerate(text.plain):
            if char.isdigit():
                text.stylize(colors["password-digit"], position, position + 1)
            elif not char.isalpha():
                text.stylize(colors["password-symbol"], position, position + 1)


class PasswordBox(TextInput):
    """Text box for a password you can edit. Hide it with `password = True`."""

    def __init__(self, value: str = "", **kwargs) -> None:
        super().__init__(value, highlighter=_PasswordColors(self), **kwargs)
