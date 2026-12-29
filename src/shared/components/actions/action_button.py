from typing import ClassVar, Literal

from textual import events
from textual.binding import Binding, BindingType
from textual.widgets import Button


class ActionButton(Button):
    """Raised button: `primary` (accent color), `secondary` (gray) or `danger` (red)."""

    BINDINGS: ClassVar[list[BindingType]] = [
        Binding("enter", "press", "Press", key_display="enter")
    ]

    DEFAULT_CSS = """
    ActionButton.-style-default {
        min-width: 0;
        padding: 0 2;
        text-style: none;
        color: $fg;
        background: $bg-button;
        border: none;
        border-top: tall $line-button-top;
        border-bottom: tall $line-button-bottom;

        &:hover {
            background: $bg-selected;
            border-top: tall $line-button-top;
        }
        &:focus {
            color: $accent;
            text-style: bold;
            background-tint: transparent;
            border-top: tall $accent;
            border-bottom: tall $accent-dark;
        }
        &.-active {
            background: $bg-button;
            border-top: tall $line-button-bottom;
            border-bottom: tall $line-button-top;
            tint: transparent;
        }

        &.-primary {
            color: $bg;
            text-style: bold;
            background: $accent;
            border-top: tall $accent-light;
            border-bottom: tall $accent-dark;

            &:hover {
                background: $accent-hover;
                border-top: tall $accent-light;
            }
            &:focus {
                color: $bg;
                text-style: bold;
                background: $accent-light;
                border-top: tall $fg;
                border-bottom: tall $accent;
            }
            &.-active {
                background: $accent;
                border-top: tall $accent-dark;
                border-bottom: tall $accent-light;
            }
        }

        &.-danger {
            color: $bg;
            text-style: bold;
            background: $error;
            border-top: tall $error-lighten-2;
            border-bottom: tall $error-darken-2;

            &:hover {
                background: $error-lighten-1;
                border-top: tall $error-lighten-2;
            }
            &:focus {
                color: $bg;
                text-style: bold;
                background: $error-lighten-1;
                border-top: tall $fg;
                border-bottom: tall $error;
            }
            &.-active {
                background: $error;
                border-top: tall $error-darken-2;
                border-bottom: tall $error-lighten-2;
            }
        }
    }
    """

    def __init__(
        self,
        label: str = "",
        variant: Literal["primary", "secondary", "danger"] = "secondary",
        **kwargs,
    ) -> None:
        super().__init__(
            label,
            variant="primary" if variant == "primary" else "default",
            **kwargs,
        )
        self.set_class(variant == "danger", "-danger")

    def on_click(self, event: events.Click) -> None:
        """Ignore the second click of a double click: it could press a button of a new window."""
        if event.chain > 1:
            event.prevent_default()
            event.stop()
