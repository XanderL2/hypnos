from textual.reactive import reactive

from core.app_data import AppData, AppDataOperations, RecentVault
from core.vault import VaultSession
from shared.themes import THEMES
from shared.vim_app import VimApp


class BaseApp(VimApp):
    """App with the shared state and the user's preferences applied."""

    _app_data: reactive[AppData] = reactive(AppDataOperations.read_data_from_json)
    _vault_session: reactive[VaultSession | None] = reactive(None)

    def __init__(self) -> None:
        super().__init__()
        self._register_themes()
        self.theme = self.app_data.preferences.theme

    # Vault Session Handling
    def close_vault_session(self) -> None:
        self._vault_session = None

    @property
    def vault_session(self) -> VaultSession | None:
        return self._vault_session

    @vault_session.setter
    def vault_session(self, session: VaultSession) -> None:
        self._vault_session = session

    # App Data Handling
    @property
    def app_data(self) -> AppData:
        return self._app_data

    def add_recent_vault(self, recent_vault: RecentVault) -> None:
        self.app_data.add_recent_vault(recent_vault)
        self.mutate_reactive(BaseApp._app_data)
        AppDataOperations.save(self.app_data)

    # Themes
    def _register_themes(self) -> None:
        for name in list(self.available_themes):
            self.unregister_theme(name)

        for theme in THEMES:
            self.register_theme(theme)
