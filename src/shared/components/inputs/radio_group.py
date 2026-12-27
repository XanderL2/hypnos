from typing import ClassVar

from textual.app import ComposeResult, RenderResult
from textual.binding import Binding, BindingType
from textual.containers import Horizontal
from textual.content import Content
from textual.events import Click
from textual.message import Message
from textual.reactive import reactive
from textual.widget import Widget


class _RadioOption(Widget, can_focus=True):
    """One option of a `RadioGroup`: ◉ when chosen, ○ when not."""

    BINDINGS: ClassVar[list[BindingType]] = [
        Binding("enter", "choose", "Choose", key_display="enter"),
        Binding("space", "choose", "Choose", show=False),
    ]

    DEFAULT_CSS = """
    _RadioOption {
        width: auto;
        height: 1;
        margin-right: 3;
        color: $fg-secondary;

        &.-chosen {
            color: $fg;
        }
        &:focus {
            color: $accent;
            text-style: underline;
        }
    }
    """

    chosen: reactive[bool] = reactive(False)

    class Chosen(Message):
        def __init__(self, option: "_RadioOption") -> None:
            super().__init__()
            self.option = option

    def __init__(self, label: str) -> None:
        super().__init__()
        self.label = label

    def render(self) -> RenderResult:
        dot = ("◉", "$accent") if self.chosen else ("○", "$fg-dim")
        return Content.assemble(dot, " ", self.label)

    def get_content_width(self, container, viewport) -> int:
        return len(self.label) + 2

    def watch_chosen(self, chosen: bool) -> None:
        self.set_class(chosen, "-chosen")

    def action_choose(self) -> None:
        self.post_message(self.Chosen(self))

    def on_click(self, event: Click) -> None:
        self.action_choose()


class RadioGroup(Horizontal):
    """Options in a row where only one can be chosen, like "◉ ChaCha20  ○ AES-256"."""

    DEFAULT_CSS = """
    RadioGroup {
        width: auto;
        height: 1;
    }
    """

    class Changed(Message):
        def __init__(self, radio_group: "RadioGroup", value: str) -> None:
            super().__init__()
            self.radio_group = radio_group
            self.value = value

        @property
        def control(self) -> "RadioGroup":
            return self.radio_group

    def __init__(self, *options: str, value: str | None = None, **kwargs) -> None:
        super().__init__(**kwargs)
        self._options = options
        self._value = value if value is not None else (options[0] if options else "")

    def compose(self) -> ComposeResult:
        for label in self._options:
            option = _RadioOption(label)
            option.chosen = label == self._value
            yield option

    @property
    def value(self) -> str:
        return self._value

    def on__radio_option_chosen(self, event: _RadioOption.Chosen) -> None:
        event.stop()
        self._value = event.option.label
        for option in self.query(_RadioOption):
            option.chosen = option is event.option
        self.post_message(self.Changed(self, self._value))
