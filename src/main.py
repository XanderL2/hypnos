from typing import ClassVar

from textual.binding import Binding, BindingType

from core.base_app.base_app import BaseApp
from features.help import HelpScreen
from features.settings import SettingsScreen
from features.unlock_vault import UnlockVaultScreen


class MyApp(BaseApp):
    # Generic bindings
    BINDINGS: ClassVar[list[BindingType]] = [
        Binding(
            "ctrl+g", "feature('generator', 'Generator')", show=False, priority=True
        ),
        Binding("ctrl+l", "lock_vault", show=False, priority=True),
    ]

    # Vim Bindings
    KEY_SEQUENCES = BaseApp.KEY_SEQUENCES | {
        "?": "open_help",
        "o": "feature('new_entry', 'New entry')",
        "i": "feature('edit', 'Edit')",
        "y": "feature('copy_password', 'Copy password')",
        "Y": "feature('copy_username', 'Copy username')",
        "v": "feature('toggle_visibility', 'Show / hide')",
        "dd": "feature('delete', 'Delete')",
        "a": "feature('audit', 'Audit')",
        "O": "feature('new_group', 'New group')",
        "r": "feature('rename_group', 'Rename group')",
        "0": "feature('open_recycle_bin', 'Recycle bin')",
        "u": "feature('restore', 'Restore')",
        "E": "feature('empty_recycle_bin', 'Empty recycle bin')",
    }

    KEY_HINTS = BaseApp.KEY_HINTS | {"?": "Help"}

    PROMPT_COMMANDS = BaseApp.PROMPT_COMMANDS | {
        "w": "feature('save', 'Save')",
        "set": "open_settings",
        "help": "open_help",
    }

    def on_mount(self) -> None:
        self.push_screen(UnlockVaultScreen())

    async def action_lock_vault(self) -> None:
        """Lock the vault, also when there are windows open on top of it."""
        if self.vault_session is not None:
            while self.screen.is_modal or isinstance(self.screen, SettingsScreen):
                self.pop_screen()
        await self.action_feature("lock", "Lock")

    def action_open_help(self) -> None:
        if not isinstance(self.screen, HelpScreen):
            self.push_screen(HelpScreen())

    def action_open_settings(self) -> None:
        if any(isinstance(screen, SettingsScreen) for screen in self.screen_stack):
            while not isinstance(self.screen, SettingsScreen):
                self.pop_screen()  # like the help, that can be open on top of it
        else:
            self.push_screen(SettingsScreen())


if __name__ == "__main__":
    app = MyApp()
    try:
        app.run()
    finally:  # also if there was an error while closing
        app.system_clipboard.clear(attempts=5)
