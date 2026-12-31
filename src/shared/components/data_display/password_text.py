from textual.app import RenderResult
from textual.content import Content
from textual.reactive import reactive
from textual.widget import Widget

from shared.utils import printable


class PasswordText(Widget):
    """Shows a password with digits and symbols in other colors, so it is easy to read."""

    ALLOW_SELECT = False  # the spaces are drawn as `·`, so the copy would be wrong

    DEFAULT_CSS = """
    PasswordText {
        width: 1fr;
        height: auto;
        color: $password-letter;
    }
    """

    value: reactive[str] = reactive("", layout=True)

    def __init__(self, value: str = "", **kwargs) -> None:
        super().__init__(**kwargs)
        self.set_reactive(PasswordText.value, value)

    def render(self) -> RenderResult:
        parts = []
        for char in printable(self.value):
            if char.isdigit():
                parts.append((char, "$password-digit"))
            elif char.isalpha() or char in "•—":
                parts.append(char)
            elif char == " ":
                parts.append(("·", "$password-symbol"))
            else:
                parts.append((char, "$password-symbol"))
        return Content.assemble(*parts)
