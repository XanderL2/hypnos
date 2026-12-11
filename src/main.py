from textual.binding import Binding

from shared.themes import THEMES, ThemeName
from shared.vim_app import VimApp
from features.command_palette import CommandPaletteScreen
from features.unlock_vault import UnlockVaultScreen

class MyApp(VimApp):

    BINDINGS = [
        Binding("ctrl+g", "feature('generator', 'Generator')", show=False, priority=True),
        Binding("ctrl+l", "feature('lock', 'Lock')", show=False, priority=True),
    ]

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
        self.theme = ThemeName.HUSH

    def on_mount(self) -> None:
        self.push_screen(UnlockVaultScreen())

    def action_open_help(self) -> None:
        if not isinstance(self.screen, CommandPaletteScreen):
            self.push_screen(CommandPaletteScreen())

    def _register_themes(self) -> None:
        for name in list(self.available_themes):
            self.unregister_theme(name)

        for theme in THEMES:
            self.register_theme(theme)


if __name__ == "__main__":
    MyApp().run()
