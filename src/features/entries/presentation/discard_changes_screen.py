from typing import ClassVar

from textual.app import ComposeResult
from textual.binding import Binding, BindingType
from textual.containers import Horizontal
from textual.screen import ModalScreen
from textual.widgets import Button, Static

from shared.components import ActionButton, AppFooter, Panel


class DiscardChangesScreen(ModalScreen[bool]):
    """Window to confirm that you want to lose what you wrote. It closes with True if you accept."""

    AUTO_FOCUS = "#cancel"  # the safe button, so a quick enter loses nothing

    BINDINGS: ClassVar[list[BindingType]] = [
        Binding("escape", "dismiss", "Cancel", key_display="q")
    ]

    DEFAULT_CSS = """
    DiscardChangesScreen {
        align: center middle;
        background: $bg-modal-dim 70%;
    }

    DiscardChangesScreen #discard-changes {
        width: 56;
        max-width: 100%;
    }

    DiscardChangesScreen #discard-changes > .panel--body {
        padding: 1 2;
        border: round $warning;
        border-title-color: $warning;
    }

    DiscardChangesScreen #discard-changes > .panel--body,
    DiscardChangesScreen #discard-changes > .panel--subtitle {
        background: $bg-modal;
    }

    DiscardChangesScreen #question {
        text-style: bold;
    }

    DiscardChangesScreen #detail {
        color: $fg-muted;
        margin-bottom: 1;
    }

    DiscardChangesScreen #buttons {
        height: auto;
        align-horizontal: right;
    }

    DiscardChangesScreen #cancel {
        margin-right: 1;
    }
    """

    def __init__(self, before_locking: bool = False) -> None:
        super().__init__()
        self.before_locking = before_locking

    def compose(self) -> ComposeResult:
        with Panel(title="Unsaved changes", subtitle="q cancel", id="discard-changes"):
            yield Static("Discard your changes?", id="question")
            yield Static("What you wrote in this entry will be lost.", id="detail")

            with Horizontal(id="buttons"):
                yield ActionButton("Cancel", id="cancel")
                accept_label = "Discard & lock" if self.before_locking else "Discard"
                yield ActionButton(accept_label, variant="danger", id="discard")

        yield AppFooter()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if self.is_active:
            self.dismiss(event.button.id == "discard")
