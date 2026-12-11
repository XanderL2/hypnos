from typing import Self

from textual.app import ComposeResult
from textual.containers import Horizontal

from .text_input import TextInput
from .toggle import Toggle


class PasswordInput(Horizontal):
    """Campo de contraseña oculto con un interruptor para mostrarla."""

    DEFAULT_CSS = """
    PasswordInput {
        height: auto;

        & > TextInput {
            width: 1fr;
        }
        & > Toggle {
            margin: 1 0 0 1;
        }
    }
    """

    def __init__(
        self,
        value: str = "",
        placeholder: str = "",
        toggle_label: str = "ver",
        **kwargs,
    ) -> None:
        super().__init__(**kwargs)
        self._value = value
        self._placeholder = placeholder
        self._toggle_label = toggle_label

    def compose(self) -> ComposeResult:
        yield TextInput(self._value, placeholder=self._placeholder, password=True)
        yield Toggle(self._toggle_label)

    @property
    def value(self) -> str:
        return self.query_one(TextInput).value

    @value.setter
    def value(self, value: str) -> None:
        self.query_one(TextInput).value = value

    def focus(self, scroll_visible: bool = True) -> Self:
        self.query_one(TextInput).focus(scroll_visible)
        return self

    def on_toggle_changed(self, event: Toggle.Changed) -> None:
        event.stop()
        self.query_one(TextInput).password = not event.value
