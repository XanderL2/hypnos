from textual.app import ComposeResult
from textual.containers import Vertical
from textual.widgets import Input

from shared.components import Field, StrengthMeter, TextInput
from shared.utils import password_strength


class MasterPasswordFields(Vertical):
    """Master password with its strength meter, and a second field to repeat it."""

    DEFAULT_CSS = """
    MasterPasswordFields {
        height: auto;
    }
    """

    def compose(self) -> ComposeResult:
        with Field("Master password"):
            yield TextInput(password=True, id="password")
            yield StrengthMeter(id="strength")

        yield Field(
            "Repeat password", TextInput(password=True, id="repeat"), id="repeat-field"
        )

    @property
    def password(self) -> str:
        return self.query_one("#password", TextInput).value

    @property
    def repeat(self) -> str:
        return self.query_one("#repeat", TextInput).value

    def on_input_changed(self, event: Input.Changed) -> None:
        if event.input.id in ("password", "repeat"):
            self._update_checks()

    def _update_checks(self) -> None:
        self.query_one("#strength", StrengthMeter).level = password_strength(
            self.password
        )

        field = self.query_one("#repeat-field", Field)
        if not self.repeat:
            field.set_hint("")
        elif self.repeat == self.password:
            field.set_hint("✓ match", "success")
        else:
            field.set_hint("✗ don't match", "error")
