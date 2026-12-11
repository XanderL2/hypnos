from textual.app import ComposeResult
from textual.containers import Horizontal
from textual.events import Click
from textual.message import Message
from textual.widgets import Label, Switch


class Toggle(Horizontal):
    """Interruptor con texto y una pista opcional en gris (p. ej. «Mayúsculas  A–Z»)."""

    DEFAULT_CSS = """
    Toggle {
        width: auto;
        height: 1;

        & > Switch.toggle--switch {
            width: 6;
            height: 1;
            padding: 0 1;
            border: none;
            background: $line-border;

            & > .switch--slider {
                color: $fg-dim;
                background: $line-border;
            }
            &.-on {
                background: $accent;
            }
            &.-on > .switch--slider {
                color: $bg;
                background: $accent;
            }
            &:hover > .switch--slider {
                color: $fg-muted;
            }
            &:hover.-on > .switch--slider {
                color: $bg;
            }
            &:focus {
                border: none;
                background-tint: transparent;
            }
        }

        & > .toggle--label {
            margin-left: 1;
            color: $fg-muted;
        }
        &.-on > .toggle--label {
            color: $fg;
        }
        & > .toggle--hint {
            margin-left: 1;
            color: $fg-muted;
        }
    }
    """

    class Changed(Message):
        def __init__(self, toggle: "Toggle", value: bool) -> None:
            super().__init__()
            self.toggle = toggle
            self.value = value

        @property
        def control(self) -> "Toggle":
            return self.toggle

    def __init__(self, label: str = "", hint: str = "", value: bool = False, **kwargs) -> None:
        super().__init__(**kwargs)
        self._label = label
        self._hint = hint
        self._initial = value
        self.set_class(value, "-on")

    def compose(self) -> ComposeResult:
        yield Switch(value=self._initial, classes="toggle--switch")
        if self._label:
            yield Label(self._label, classes="toggle--label")
        if self._hint:
            yield Label(self._hint, classes="toggle--hint")

    @property
    def value(self) -> bool:
        return self.query_one(Switch).value

    @value.setter
    def value(self, value: bool) -> None:
        self.query_one(Switch).value = value

    def on_switch_changed(self, event: Switch.Changed) -> None:
        event.stop()
        self.set_class(event.value, "-on")
        self.post_message(self.Changed(self, event.value))

    def on_click(self, event: Click) -> None:
        self.query_one(Switch).toggle()
