from textual.app import RenderResult
from textual.content import Content
from textual.reactive import reactive
from textual.widget import Widget

COLORS = [
    "$strength-weak",
    "$strength-weak",
    "$strength-weak",
    "$strength-fair",
    "$strength-strong",
    "$strength-strong",
]


class StrengthBar(Widget):
    """Dumb component: thin line that fills up with the strength of the password (0-5)."""

    DEFAULT_CSS = """
    StrengthBar {
        height: 1;
    }
    """

    level: reactive[int] = reactive(0)

    def render(self) -> RenderResult:
        filled = self.size.width * self.level // 5
        return Content.assemble(
            ("━" * filled, COLORS[self.level]),
            ("━" * (self.size.width - filled), "$bg-selected"),
        )
