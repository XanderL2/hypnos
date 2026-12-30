import re
from typing import ClassVar

from textual.app import ComposeResult
from textual.binding import Binding, BindingType
from textual.containers import Horizontal
from textual.content import Content
from textual.screen import ModalScreen
from textual.widgets import Button, Static

from shared.components import ActionButton, Alert, AppFooter, Panel


class DeleteForeverScreen(ModalScreen[bool]):
    """Window to confirm something that can't be undone. It closes with True if you accept."""

    AUTO_FOCUS = "#cancel"  # the safe button, so a quick enter deletes nothing

    BINDINGS: ClassVar[list[BindingType]] = [
        Binding("escape", "dismiss", "Cancel", key_display="q")
    ]

    DEFAULT_CSS = """
    DeleteForeverScreen {
        align: center middle;
        background: $bg-modal-dim 70%;
    }

    DeleteForeverScreen #delete-forever-window {
        width: 64;
        max-width: 100%;
    }

    DeleteForeverScreen #delete-forever-window > .panel--body {
        padding: 1 4;
        border: round $error;
        border-title-color: $error;
    }

    DeleteForeverScreen #delete-forever-window > .panel--body,
    DeleteForeverScreen #delete-forever-window > .panel--subtitle {
        background: $bg-modal;
    }

    DeleteForeverScreen #question {
        text-style: bold;
        text-wrap: nowrap;
        text-overflow: ellipsis;
    }

    DeleteForeverScreen #detail {
        color: $fg-muted;
        text-wrap: nowrap;
        text-overflow: ellipsis;
    }

    DeleteForeverScreen Alert {
        margin: 1 0;
    }

    DeleteForeverScreen #buttons {
        height: auto;
        align-horizontal: right;
    }

    DeleteForeverScreen #cancel {
        margin-right: 2;
    }
    """

    def __init__(self, question: str, detail: str) -> None:
        super().__init__()
        self._question = question
        self._detail = detail

    def compose(self) -> ComposeResult:
        with Panel(
            title="Delete forever", subtitle="q cancel", id="delete-forever-window"
        ):
            yield Static(Content(self._in_one_line(self._question)), id="question")
            yield Static(Content(self._in_one_line(self._detail)), id="detail")

            yield Alert("You can't undo this.", tone="warning")

            with Horizontal(id="buttons"):
                yield ActionButton("Cancel", id="cancel")
                yield ActionButton("Delete forever", variant="danger", id="confirm")

        yield AppFooter()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if self.is_active:
            self.dismiss(event.button.id == "confirm")

    @staticmethod
    def _in_one_line(text: str) -> str:
        return re.sub(r"\s", " ", text)
