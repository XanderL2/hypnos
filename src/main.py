from textual.binding import Binding

from core.base_app.base_app import BaseApp
from features.help import HelpScreen
from features.unlock_vault import UnlockVaultScreen


class MyApp(BaseApp):

    # Generic bindings
    BINDINGS = (
        Binding(
            "ctrl+g", "feature('generator', 'Generator')", show=False, priority=True
        ),
        Binding("ctrl+l", "feature('lock', 'Lock')", show=False, priority=True),
    )

    # Vim Bindings
    KEY_SEQUENCES = BaseApp.KEY_SEQUENCES | {
        "?": "open_help",
        "o": "feature('new_entry', 'New entry')",
        "i": "feature('edit_entry', 'Edit')",
        "y": "feature('copy_password', 'Copy password')",
        "Y": "feature('copy_username', 'Copy username')",
        "v": "feature('toggle_visibility', 'Show / hide')",
        "f": "feature('toggle_favorite', 'Favorite')",
        "dd": "feature('delete_entry', 'Delete')",
        "a": "feature('audit', 'Audit')",
        "O": "feature('new_group', 'New group')",
    }

    KEY_HINTS = BaseApp.KEY_HINTS | {"?": "Help"}

    COMMANDS = BaseApp.COMMANDS | {
        "w": "feature('save', 'Save')",
        "set": "feature('settings', 'Settings')",
        "help": "open_help",
    }

    def on_mount(self) -> None:
        self.push_screen(UnlockVaultScreen())

    def action_open_help(self) -> None:
        if not isinstance(self.screen, HelpScreen):
            self.push_screen(HelpScreen())


if __name__ == "__main__":
    MyApp().run()
