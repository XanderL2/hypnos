from typing import Literal

from textual.widgets import Button


class ActionButton(Button):
    """Botón con relieve: `primary` (color de acento) o `secondary` (gris)."""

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
            text-style: none;
            background-tint: $fg 8%;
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
                text-style: bold;
            }
            &.-active {
                background: $accent;
                border-top: tall $accent-dark;
                border-bottom: tall $accent-light;
            }
        }
    }
    """

    def __init__(
        self,
        label: str = "",
        variant: Literal["primary", "secondary"] = "secondary",
        **kwargs,
    ) -> None:
        super().__init__(
            label,
            variant="primary" if variant == "primary" else "default",
            **kwargs,
        )
