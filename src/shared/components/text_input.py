from textual.widgets import Input


class TextInput(Input):
    """Text box: dark background, thin border, accent border when focused."""

    DEFAULT_CSS = """
    TextInput {
        background: $bg-deepest;
        border: solid $line-border;
        padding: 0 1;

        &:focus {
            border: solid $accent;
            background-tint: transparent;
        }
        &.-invalid {
            border: solid $error;
        }
    }
    """
