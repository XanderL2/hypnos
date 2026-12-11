from textual.app import ComposeResult
from textual.containers import Vertical
from textual.widget import Widget
from textual.widgets import Label


class Panel(Vertical):
    """Recuadro con borde, título a la izquierda y subtítulo a la derecha."""

    DEFAULT_CSS = """
    Panel {
        height: auto;
    }

    Panel > .panel--body {
        height: auto;
        border: round $line-border;
        border-title-color: $fg-secondary;
        border-title-style: bold;
        padding: 1 2;
    }

    Panel.-accent > .panel--body {
        border: round $accent;
        border-title-color: $accent;
    }

    Panel > .panel--subtitle {
        position: absolute;
        width: auto;
        padding: 0 1;
        color: $fg-muted;
        background: $background;
    }
    """

    def __init__(
        self,
        *children: Widget,
        title: str = "",
        subtitle: str = "",
        accent: bool = False,
        **kwargs,
    ) -> None:
        super().__init__(**kwargs)
        self._content = list(children)
        self._title = title
        self._subtitle = subtitle
        self.set_class(accent, "-accent")

    def compose_add_child(self, widget: Widget) -> None:
        self._content.append(widget)

    def compose(self) -> ComposeResult:
        body = Vertical(*self._content, classes="panel--body")
        body.border_title = self._title
        yield body

        if self._subtitle:
            yield Label(self._subtitle, classes="panel--subtitle")

    def on_resize(self) -> None:
        for label in self.query_children(".panel--subtitle"):
            label.styles.offset = (self.size.width - label.outer_size.width - 2, 0)
