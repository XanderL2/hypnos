from typing import Literal

from textual.widgets import Static

Tone = Literal["info", "success", "warning", "error"]

ICONS = {"info": "ℹ", "success": "✓", "warning": "⚠", "error": "✗"}


class Alert(Static):
    """Colored box with an icon and a short message (info, success, warning or error)."""

    DEFAULT_CSS = """
    Alert {
        width: 100%;
        height: auto;
        padding: 0 1;

        &.-info { color: $accent-secondary; background: $accent-secondary 10%; }
        &.-success { color: $success; background: $success 10%; }
        &.-warning { color: $warning; background: $warning 10%; }
        &.-error { color: $error; background: $error 10%; }
    }
    """

    def __init__(self, message: str, tone: Tone = "info", **kwargs) -> None:
        super().__init__(f"{ICONS[tone]} {message}", **kwargs)
        self.add_class(f"-{tone}")
