from textual.binding import Binding

from core.app_data import AppDataOperations
from features.help import HelpScreen
from features.unlock_vault import UnlockVaultScreen
from shared.themes import THEMES
from shared.vim_app import VimApp


class MyApp(VimApp):

    # Generic bindings
    BINDINGS = (
        Binding(
            "ctrl+g", "feature('generator', 'Generator')", show=False, priority=True
        ),
        Binding("ctrl+l", "feature('lock', 'Lock')", show=False, priority=True),
    )

    # Vim Bindings
    KEY_SEQUENCES = VimApp.KEY_SEQUENCES | {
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

    KEY_HINTS = VimApp.KEY_HINTS | {"?": "Help"}

    COMMANDS = VimApp.COMMANDS | {
        "w": "feature('save', 'Save')",
        "set": "feature('settings', 'Settings')",
        "help": "open_help",
    }

    def __init__(self) -> None:
        super().__init__()

        self._register_themes()

        self.data_state = AppDataOperations.read_data_from_json()
        self.theme = self.data_state.preferences.theme

    def on_mount(self) -> None:
        self.push_screen(UnlockVaultScreen())

    def action_open_help(self) -> None:
        if not isinstance(self.screen, HelpScreen):
            self.push_screen(HelpScreen())

    def _register_themes(self) -> None:
        for name in list(self.available_themes):
            self.unregister_theme(name)

        for theme in THEMES:
            self.register_theme(theme)


if __name__ == "__main__":
    MyApp().run()
