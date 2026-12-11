from textual.widgets import Input


class TextInput(Input):
    """Campo de texto: fondo oscuro, borde fino y borde de acento con foco."""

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
