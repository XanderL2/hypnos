from textual.app import App
from screens import HomeScreen
from shared.themes import THEMES, THEME_NAMES

class MyApp(App):

    def __init__(self) -> None:
        super().__init__()

        #* Themes
        self._registerThemes()
        self.theme = THEME_NAMES.DRACULA

    def on_mount(self) -> None:
        self.push_screen(HomeScreen())



    def _registerThemes(self) -> None: 
        for name in list(self.available_themes):
            self.unregister_theme(name)

        for theme in THEMES:
            self.register_theme(theme)




if __name__ == "__main__":
    MyApp().run()
