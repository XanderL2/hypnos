import re

from textual.app import ComposeResult
from textual.containers import Horizontal, Vertical
from textual.widgets import Label

from shared.components import Field, TextInput
from shared.errors import FormError
from shared.utils import has_control_characters, visible_text

from ...domain.settings_entities import Identity


class IdentityFields(Vertical):
    """Dumb component: the name and the email, and a note that says if they are saved."""

    DEFAULT_CSS = """
    IdentityFields {
        height: auto;
    }

    IdentityFields > Horizontal {
        height: auto;
    }

    IdentityFields Field {
        width: 1fr;
    }

    IdentityFields #name-field {
        margin-right: 2;
    }

    IdentityFields #identity-note {
        color: $success;

        &.-changed { color: $warning; }
    }
    """

    def __init__(self, identity: Identity) -> None:
        super().__init__()
        self._saved = identity

    def compose(self) -> ComposeResult:
        with Horizontal():
            yield Field(
                "Your name", TextInput(self._saved.name, id="name"), id="name-field"
            )
            yield Field(
                "Base email for aliases", TextInput(self._saved.email, id="email")
            )
        yield Label(id="identity-note")

    def on_mount(self) -> None:
        self._update_note()

    @property
    def identity(self) -> Identity:
        return Identity(
            name=self.query_one("#name", TextInput).value.strip(),
            email=self.query_one("#email", TextInput).value.strip(),
        )

    @property
    def has_changes(self) -> bool:
        return self.identity != self._saved

    def show_saved(self, identity: Identity) -> None:
        self._saved = identity
        self._update_note()

    def check_data(self) -> None:
        """Raise a `FormError` with the first problem. Both can be empty."""
        identity = self.identity
        has_hidden_letters = visible_text(identity.email) != identity.email
        if has_hidden_letters or has_control_characters(identity.name + identity.email):
            raise FormError("There are characters that can't be used.")
        if identity.email and not re.fullmatch(r"[^@\s]+@[^@\s]+", identity.email):
            raise FormError("Write a complete email, like ana@example.com.")

    def on_input_changed(self) -> None:
        self._update_note()

    def _update_note(self) -> None:
        note = self.query_one("#identity-note", Label)
        note.set_class(self.has_changes, "-changed")
        note.update(
            "◇ Not saved yet: press ^s"
            if self.has_changes
            else "◆ Encrypted inside the vault"
        )
