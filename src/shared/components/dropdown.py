from textual.widgets import Select


class Dropdown(Select):
    """Dropdown list that looks like `TextInput`."""

    DEFAULT_CSS = """
    Dropdown {
        background: transparent;

        & > SelectCurrent {
            background: $bg-deepest;
            border: solid $line-border;
            padding: 0 1;

            & .arrow {
                color: $fg-muted;
            }
        }
        &:focus > SelectCurrent {
            border: solid $accent;
            background-tint: transparent;
        }
        & > SelectOverlay {
            background: $bg-modal;
            border: solid $accent;
        }
    }
    """
