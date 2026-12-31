import asyncio
import signal
from contextlib import suppress
from functools import partial

from rich.cells import cached_cell_len
from rich.segment import Segments
from rich.traceback import Traceback
from textual.await_complete import AwaitComplete
from textual.reactive import reactive

from core.app_data import AppData, AppDataOperations, RecentVault, ThemeName
from core.vault import VaultOperations, VaultSession
from shared.themes import THEMES
from shared.vim_app import VimApp

from .system_clipboard import SystemClipboard
from .terminal_safety import hide_control_characters


class BaseApp(VimApp):
    """App with the shared state and the user's preferences applied."""

    CLIPBOARD_SECONDS = 20
    """How long the copied passwords and usernames stay in the clipboard."""

    CLEAR_AGAIN_SECONDS = 1
    """How long to wait to try again if the clipboard can't be cleared."""

    LOCK_AFTER_MINUTES = 5
    """The vault locks itself after this time without keys or mouse."""

    app_data: reactive[AppData] = reactive(AppDataOperations.read_data_from_json)
    vault_session: reactive[VaultSession | None] = reactive(None)

    def __init__(self) -> None:
        super().__init__()
        hide_control_characters()
        self.system_clipboard = SystemClipboard()
        self._copied_text: str | None = None
        self._terminal_has_text = False
        self._copy_number = 0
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
        cached_cell_len.cache_clear()  # it keeps the last texts that were drawn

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
            AppDataOperations.add_recent_vault(recent_vault)
        except OSError:
            self.notify(
                "The recent vaults list could not be saved.", severity="warning"
            )

    # Clipboard Handling
    def copy_for_a_while(self, text: str) -> None:
        """Copy it, and remove it after `CLIPBOARD_SECONDS` or when the app closes."""
        if not self.system_clipboard.copy(text):
            self.copy_to_clipboard(text)  # Textual asks the terminal to copy it
            self._terminal_has_text = True
        self._clipboard = text  # what `^v` pastes in the app
        self._copied_text = text

        self._copy_number += 1
        self.set_timer(
            self.CLIPBOARD_SECONDS, partial(self._end_copy, self._copy_number)
        )

    def _end_copy(self, number: int, attempts_left: int = 10) -> None:
        if number != self._copy_number:
            return  # something else was copied after it, with its own time

        self._clear_terminal_clipboard()
        if self.system_clipboard.clear():
            return
        if attempts_left > 0:
            self.set_timer(
                self.CLEAR_AGAIN_SECONDS,
                partial(self._end_copy, number, attempts_left - 1),
            )
        elif self.system_clipboard.clear_failed:
            self.notify(
                "The clipboard could not be cleared. Copy something else to remove it.",
                severity="error",
            )

    def _clear_terminal_clipboard(self) -> None:
        """The terminal can't be asked what it has. But we know what was copied in the app."""
        if self.clipboard in ("", self._copied_text):
            if self._terminal_has_text:
                self.copy_to_clipboard(" ")  # tmux ignores an empty text
            self._clipboard = ""
        self._terminal_has_text = False
        self._copied_text = None

    def clear_clipboard_now(self) -> None:
        self._copy_number += 1  # the times that are waiting have nothing to do
        self._clear_terminal_clipboard()
        self.system_clipboard.clear(attempts=5)

    def on_mount(self) -> None:
        """Close well if the window of the terminal is closed. Windows doesn't have these signals."""
        with suppress(NotImplementedError, AttributeError, RuntimeError, ValueError):
            for name in ("SIGHUP", "SIGTERM"):
                asyncio.get_running_loop().add_signal_handler(
                    getattr(signal, name), self._close_by_signal
                )

    def _fatal_error(self) -> None:
        """Like the one of Textual, but its report shows the variables: also passwords."""
        if self.debug:  # `textual run --dev`, with the vaults of the tests
            super()._fatal_error()
            return

        self.bell()
        report = Traceback(width=None)
        self._exit_renderables.append(
            Segments(self.console.render(report, self.console.options))
        )
        self._close_messages_no_wait()

    def _close_by_signal(self) -> None:
        self.clear_clipboard_now()
        self.exit()

    def on_unmount(self) -> None:
        self.clear_clipboard_now()

    # Themes
    def change_theme(self, name: ThemeName) -> None:
        """Textual paints the app again. It is also the theme for the next time."""
        self.theme = name
        self.app_data.preferences.theme = name
        try:
            AppDataOperations.change_theme(name)
        except OSError:
            self.notify("The theme could not be saved.", severity="warning")

    def refresh_css(self, animate: bool = True) -> None:
        """Like the one of Textual, but the screens that are not seen wait for `pop_screen`.

        With a big vault behind, each change of theme took more than a second.
        """
        if not self.screen_stack:
            super().refresh_css(animate)
            return

        self.stylesheet.set_variables(self.get_css_variables())
        self.stylesheet.reparse()
        self.stylesheet.update(self, animate=animate)
        if self.screen.is_mounted:
            self.screen._refresh_layout(self.size)
        self.screen._css_update_count = self._css_update_count
        if self.screen.styles.background.a == 1:  # it covers the others
            return
        for screen in self._background_screens:
            self.stylesheet.update(screen, animate=animate)
            screen._css_update_count = self._css_update_count

    def pop_screen(self) -> AwaitComplete:
        closing = super().pop_screen()
        if self.screen._css_update_count != self._css_update_count:
            self.refresh_css(animate=False)
        return closing

    def _register_themes(self) -> None:
        for name in list(self.available_themes):
            self.unregister_theme(name)

        for theme in THEMES:
            self.register_theme(theme)
