from textual.content import Content
from textual.events import Click
from textual.widgets import Header


class AppHeader(Header):
    """Cabecera de la app: icono, título · subtítulo y reloj."""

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

    def format_title(self) -> Content:
        titulo = self.screen_title
        subtitulo = self.screen_sub_title
        if not subtitulo:
            return Content(titulo)
        return Content.assemble(titulo, (f" · {subtitulo}", "$fg-muted"))

    def _on_click(self, event: Click) -> None:
        event.prevent_default()  