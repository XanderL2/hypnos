from textual.app import App
from shared.themes import THEMES, THEME_NAMES
from features.unlock_vault import UnlockVaultScreen

class MyApp(App):

    def __init__(self) -> None:
        super().__init__()

        #* Themes
        self._register_themes()
        self.theme = THEME_NAMES.HUSH

    def on_mount(self) -> None:
        self.push_screen(UnlockVaultScreen())



    def _register_themes(self) -> None: 
        for name in list(self.available_themes):
            self.unregister_theme(name)

        for theme in THEMES:
            self.register_theme(theme)




if __name__ == "__main__":
    MyApp().run()
