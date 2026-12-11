from textual.app import ComposeResult, RenderResult
from textual.containers import Horizontal
from textual.reactive import reactive
from textual.widget import Widget
from textual.widgets import Label

LEVELS = ["", "muy débil", "débil", "aceptable", "fuerte", "muy fuerte"]
TONES = ["", "weak", "weak", "fair", "strong", "strong"]


class _Segment(Widget):
    DEFAULT_CSS = """
    _Segment {
        width: 1fr;
        height: 1;
        margin-right: 1;
        color: $bg-selected;
    }
    _Segment.-weak { color: $strength-weak; }
    _Segment.-fair { color: $strength-fair; }
    _Segment.-strong { color: $strength-strong; }
    """

    def render(self) -> RenderResult:
        return "▬" * self.size.width


class StrengthMeter(Horizontal):
    """Barra de 5 segmentos con el nivel de fuerza (0-5) y un detalle opcional."""

    DEFAULT_CSS = """
    StrengthMeter {
        height: 1;

        & > .strength--label {
            margin-left: 1;
        }
        & > .strength--label.-weak { color: $strength-weak; }
        & > .strength--label.-fair { color: $strength-fair; }
        & > .strength--label.-strong { color: $strength-strong; }
        & > .strength--detail {
            margin-left: 1;
            color: $fg-muted;
        }
    }
    """

    level: reactive[int] = reactive(0)
    detail: reactive[str] = reactive("")

    def __init__(self, level: int = 0, detail: str = "", **kwargs) -> None:
        super().__init__(**kwargs)
        self.set_reactive(StrengthMeter.level, max(0, min(5, level)))
        self.set_reactive(StrengthMeter.detail, detail)

    def compose(self) -> ComposeResult:
        for _ in range(5):
            yield _Segment()
        yield Label(classes="strength--label")
        yield Label(classes="strength--detail")

    def on_mount(self) -> None:
        self._refresh_meter()

    def watch_level(self) -> None:
        if self.is_mounted:
            self._refresh_meter()

    def watch_detail(self) -> None:
        if self.is_mounted:
            self._refresh_meter()

    def _refresh_meter(self) -> None:
        level = max(0, min(5, self.level))
        tone = TONES[level]
        for index, segment in enumerate(self.query(_Segment), start=1):
            segment.set_classes("-" + tone if index <= level else "")
        label = self.query_one(".strength--label", Label)
        label.set_classes(f"strength--label -{tone}" if tone else "strength--label")
        label.update(LEVELS[level])
        self.query_one(".strength--detail", Label).update(self.detail)
