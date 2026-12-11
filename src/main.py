from textual.binding import Binding

from shared.themes import THEMES, ThemeName
from shared.vim_app import VimApp
from features.command_palette import CommandPaletteScreen
from features.unlock_vault import UnlockVaultScreen

class MyApp(VimApp):

    BINDINGS = [
        Binding("P", "open_palette", "Palette", priority=True),
    ]

    NORMAL_MODE_ACTIONS = VimApp.NORMAL_MODE_ACTIONS | {"open_palette"}

    def __init__(self) -> None:
        super().__init__()

        self._register_themes()
        self.theme = ThemeName.HUSH

    def on_mount(self) -> None:
        self.push_screen(UnlockVaultScreen())

    def action_open_palette(self) -> None:
        if not isinstance(self.screen, CommandPaletteScreen):
            self.push_screen(CommandPaletteScreen())

    def _register_themes(self) -> None:
        for name in list(self.available_themes):
            self.unregister_theme(name)

        for theme in THEMES:
            self.register_theme(theme)


if __name__ == "__main__":
    MyApp().run()
