import rich.control
import textual.content

from shared.utils import CONTROL_CHARACTERS


def hide_control_characters() -> None:
    """A file name or a text of a vault could give orders to the terminal, like `ESC ]52`.

    Textual and Rich only take out 5 of these characters. All that is drawn goes through
    their two tables, so here it is done for the whole app.
    """
    for table in (
        textual.content._CONTROL_STRIP_TRANSLATE,
        rich.control._CONTROL_STRIP_TRANSLATE,
    ):
        table.update(CONTROL_CHARACTERS)  # pyright: ignore[reportCallIssue, reportArgumentType]
