from textual.reactive import reactive

from core.app_data import AppData, AppDataOperations
from core.vault_session import VaultSession
from shared.themes import THEMES
from shared.vim_app import VimApp


class BaseApp(VimApp):
    """App with the shared state and the user's preferences applied."""

    app_data: reactive[AppData] = reactive(AppDataOperations.read_data_from_json)
    vault_session: reactive[VaultSession | None] = reactive(None)

    def __init__(self) -> None:
        super().__init__()
        self._register_themes()
        self.theme = self.app_data.preferences.theme

    def _register_themes(self) -> None:
        for name in list(self.available_themes):
            self.unregister_theme(name)

        for theme in THEMES:
            self.register_theme(theme)
