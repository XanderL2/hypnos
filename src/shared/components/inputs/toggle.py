from typing import ClassVar

from textual.app import ComposeResult, RenderResult
from textual.binding import Binding, BindingType
from textual.containers import Horizontal
from textual.content import Content
from textual.events import Click
from textual.message import Message
from textual.widgets import Label, Switch


class _TrackSwitch(Switch):
    """Switch drawn with full cells: a colored track and a 2-cell knob."""

    BINDINGS: ClassVar[list[BindingType]] = [
        Binding("enter", "toggle_switch", "Toggle", key_display="enter"),
        Binding("space", "toggle_switch", "Toggle", show=False),
    ]

    def render(self) -> RenderResult:
        width = max(self.size.width, 2)
        knob_cells = range(width - 2, width) if self.value else range(2)
        active = self.has_focus or self.mouse_hover
        if self.value:
            track = "$accent" if active else "$accent-dark"
            knob = "$accent-light"
        else:
            track = "$line-border"
            knob = "$fg-muted" if active else "$fg-dim"
        return Content.assemble(
            *[
                (" ", f"on {knob if index in knob_cells else track}")
                for index in range(width)
            ]
        )


class Toggle(Horizontal):
    """On/off switch with a label and an optional gray hint (e.g. "Uppercase  A–Z")."""

    DEFAULT_CSS = """
    Toggle {
        width: auto;
        height: 1;

        & > _TrackSwitch {
            width: 4;
            height: 1;
            padding: 0;
            border: none;
            background: transparent;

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
        &:focus-within > .toggle--label {
            color: $accent;
            text-style: underline;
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

    def __init__(
        self, label: str = "", hint: str = "", value: bool = False, **kwargs
    ) -> None:
        super().__init__(**kwargs)
        self._label = label
        self._hint = hint
        self._initial = value
        self.set_class(value, "-on")

    def compose(self) -> ComposeResult:
        yield _TrackSwitch(value=self._initial)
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
