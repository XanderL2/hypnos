from textual.reactive import reactive

from core.app_data import AppData, AppDataOperations, RecentVault
from core.vault import VaultOperations, VaultSession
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

        # Classes that the screens get for their size, to adapt their design
        self.HORIZONTAL_BREAKPOINTS = [(0, "-narrow"), (114, "-wide")]
        self.VERTICAL_BREAKPOINTS = [(0, "-short"), (32, "-tall")]

    # Vault Session Handling
    def close_vault_session(self) -> None:
        self.vault_session = None
        self._clipboard = (
            ""  # what `^v` pastes in the app, not the clipboard of the system
        )

    def refresh_vault_session(self) -> None:
        """Call it after changing the vault, to show the changes on the screens."""
        if self.vault_session is None:
            return

        self.vault_session = VaultOperations.refresh_session(self.vault_session)

    # App Data Handling
    def add_recent_vault(self, recent_vault: RecentVault) -> None:
        self.app_data.add_recent_vault(recent_vault)
        self.mutate_reactive(BaseApp.app_data)

        try:
            AppDataOperations.save(self.app_data)
        except OSError:
            self.notify(
                "The recent vaults list could not be saved.", severity="warning"
            )

    # Themes
    def _register_themes(self) -> None:
        for name in list(self.available_themes):
            self.unregister_theme(name)

        for theme in THEMES:
            self.register_theme(theme)
