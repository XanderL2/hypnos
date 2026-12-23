from textual.app import ComposeResult
from textual.containers import Horizontal
from textual.widgets import Static


class NewGroupButton(Horizontal):
    """Dumb component: dashed box that does the same as the `O` key when you click on it."""

    DEFAULT_CSS = """
    NewGroupButton {
        height: 3;
        padding: 0 1;
        border: dashed $line-border;
        color: $fg-muted;

        &:hover { color: $fg; background: $bg-surface; }

        & > #new-group-text { width: 1fr; }
        & > #new-group-key { width: auto; color: $fg-dim; }
    }
    """

    def compose(self) -> ComposeResult:
        yield Static("[b $accent]+[/] New group", id="new-group-text")
        yield Static("O", id="new-group-key")

    async def on_click(self) -> None:
        await self.run_action("app.feature('new_group', 'New group')")
