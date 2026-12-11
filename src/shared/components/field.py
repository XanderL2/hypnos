from typing import Literal

from textual.app import ComposeResult
from textual.containers import Horizontal, Vertical
from textual.widget import Widget
from textual.widgets import Label

Tone = Literal["muted", "success", "warning", "error"]


class Field(Vertical):
    """Etiqueta encima del contenido, con un aviso opcional a la derecha."""

    DEFAULT_CSS = """
    Field {
        height: auto;
        margin-bottom: 1;

        & > .field--header {
            height: 1;
        }
        & .field--label {
            width: 1fr;
            color: $fg-muted;
        }
        & .field--hint {
            color: $fg-muted;
        }
        & .field--hint.-success { color: $success; }
        & .field--hint.-warning { color: $warning; }
        & .field--hint.-error { color: $error; }
    }
    """

    def __init__(
        self,
        label: str,
        *children: Widget,
        hint: str = "",
        hint_tone: Tone = "muted",
        **kwargs,
    ) -> None:
        super().__init__(**kwargs)
        self._content = list(children)
        self._label = label
        self._hint = hint
        self._hint_tone = hint_tone

    def compose_add_child(self, widget: Widget) -> None:
        self._content.append(widget)

    def compose(self) -> ComposeResult:
        with Horizontal(classes="field--header"):
            yield Label(self._label, classes="field--label")
            if self._hint:
                yield Label(self._hint, classes=f"field--hint -{self._hint_tone}")
        yield from self._content
