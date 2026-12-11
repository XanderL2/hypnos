from textual.content import Content
from textual.events import Click
from textual.widgets import Header


class AppHeader(Header):
    """App header: icon, title · subtitle and clock."""

    DEFAULT_CSS = """
    AppHeader {
        background: $bg-bar;
        color: $fg-secondary;
    }
    AppHeader HeaderIcon {
        color: $accent;
        width: 4;
    }
    AppHeader HeaderClock {
        background: transparent;
        color: $fg-muted;
    }
    """

    def __init__(self, **kwargs) -> None:
        kwargs.setdefault("time_format", "%H:%M")
        super().__init__(show_clock=True, **kwargs)
        self.icon = "☰"

    def format_title(self) -> Content:
        title = self.screen_title
        subtitle = self.screen_sub_title
        if not subtitle:
            return Content(title)
        return Content.assemble(title, (f" · {subtitle}", "$fg-muted"))

    def _on_click(self, event: Click) -> None:
        event.prevent_default()  