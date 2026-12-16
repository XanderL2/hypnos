from textual.app import ComposeResult
from textual.containers import Vertical
from textual.widgets import Static

LOGO = """\
╔═╗ ╔═╗ ╔═╗ ╔═╗
║ ║ ║ ║ ║ ║ ║ ║
╚═╝ ╚═╝ ╚═╝ ╚═╝"""


class Brand(Vertical):
    """Logo of the app with its tagline below."""

    DEFAULT_CSS = """
    Brand {
        width: 100%;
        height: auto;
    }

    Brand #logo {
        width: 100%;
        content-align: center middle;
        color: $accent;
        text-style: bold;
    }

    Brand #tagline {
        width: 100%;
        content-align: center middle;
        color: $fg-muted;
        margin: 1 0 2 0;
    }
    """

    def compose(self) -> ComposeResult:
        yield Static(LOGO, id="logo")
        yield Static("secrets that make no noise", id="tagline")
