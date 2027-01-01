import sys
import time
from functools import partial
from typing import ClassVar

from textual import events
from textual.binding import Binding, BindingType

from core.base_app.base_app import BaseApp
from features.entries.presentation.components.entry_window import EntryWindow
from features.entries.presentation.discard_changes_screen import DiscardChangesScreen
from features.help import HelpScreen
from features.settings import SettingsScreen
from features.unlock_vault import UnlockVaultScreen


class HypnosApp(BaseApp):
    TITLE = "Hypnos"

    # Generic bindings
    BINDINGS: ClassVar[list[BindingType]] = [
        Binding("ctrl+l", "lock_vault", show=False, priority=True),
    ]

    # Vim Bindings
    KEY_SEQUENCES = BaseApp.KEY_SEQUENCES | {
        "?": "open_help",
        "o": "feature('new_entry', 'New entry')",
        "i": "feature('edit', 'Edit')",
        "y": "feature('copy_password', 'Copy password')",
        "Y": "feature('copy_username', 'Copy username')",
        "v": "feature('toggle_notes', 'Show notes')",
        "V": "feature('toggle_password', 'Show password')",
        "dd": "feature('delete', 'Delete')",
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

    def __init__(self) -> None:
        super().__init__()
        self._last_used = self._clock()
        self._news_after_locking: str | None = None

    def on_mount(self) -> None:
        self.push_screen(UnlockVaultScreen())
        # `call_later`: locking from the timer itself leaves the entries in memory
        self.set_interval(1, partial(self.call_later, self._lock_if_not_used))

    # ── Locking ────────────────────────────────────────────────────────

    async def on_event(self, event: events.Event) -> None:
        """Every key and mouse event counts as using the app."""
        is_input = isinstance(event, (events.InputEvent, events.Paste))
        if not is_input or event.is_forwarded:
            await super().on_event(event)
            return
        if not self.screen_stack:  # the app is closing
            return

        # The computer could be sleeping: this can come before the timer
        was_locked_now = await self._lock_if_not_used()
        self._last_used = self._clock()
        # Not with a mouse that only moves over the window: nobody would read it
        is_back = isinstance(event, (events.Key, events.MouseDown, events.Paste))
        if is_back and self._news_after_locking is not None:
            self.notify(self._news_after_locking, severity="warning", timeout=10)
            self._news_after_locking = None
        if not was_locked_now:  # that key was for the vault, not for the password box
            await super().on_event(event)

    @staticmethod
    def _clock() -> float:
        """Seconds that also count while the computer sleeps, and nobody can change."""
        if sys.platform == "win32":
            return time.monotonic()
        # Linux has its own clock for it. In macOS the normal one already does it
        return time.clock_gettime(getattr(time, "CLOCK_BOOTTIME", time.CLOCK_MONOTONIC))

    async def _lock_if_not_used(self) -> bool:
        """Lock the vault without asking: there is nobody to answer. True if it did."""
        seconds = self._clock() - self._last_used
        if self.vault_session is None or seconds < self.LOCK_AFTER_MINUTES * 60:
            return False

        self._last_used = self._clock()  # so it doesn't lock twice
        self._news_after_locking = (
            f"Locked after {self.LOCK_AFTER_MINUTES} minutes of inactivity."
        )
        if self._has_unsaved_changes():
            self._news_after_locking += " The entry you were writing was not saved."
        await self._lock_vault()
        self.clear_clipboard_now()
        return True

    def _has_unsaved_changes(self) -> bool:
        return any(
            isinstance(screen, EntryWindow) and screen.has_changes
            for screen in self.screen_stack
        )

    async def action_lock_vault(self) -> None:
        """Lock the vault, also when there are windows open on top of it.

        If there is an entry with changes that are not saved, it asks first.
        """
        question = self.screen
        if isinstance(question, DiscardChangesScreen) and question.before_locking:
            return
        while any(isinstance(s, DiscardChangesScreen) for s in self.screen_stack):
            self.pop_screen()  # only one question at a time: the one to lock

        if self._has_unsaved_changes():
            if self._prompt is not None:
                self.close_prompt()
            self.push_screen(
                DiscardChangesScreen(before_locking=True), self._lock_if_accepted
            )
        else:
            await self._lock_vault()

    async def _lock_if_accepted(self, accepted: bool | None) -> None:
        if accepted:
            await self._lock_vault()

    async def _lock_vault(self) -> None:
        was_open = self.vault_session is not None
        if was_open:
            while self.screen.is_modal or isinstance(self.screen, SettingsScreen):
                self.pop_screen()
        await self.action_feature("lock", "Lock")
        if was_open and isinstance(self.screen, UnlockVaultScreen):
            self.screen.focus_password()  # or the password would be typed as shortcuts

    # ── Screens ────────────────────────────────────────────────────────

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
    app = HypnosApp()
    try:
        app.run()
    finally:  # also if there was an error while closing
        app.system_clipboard.clear(attempts=5)
