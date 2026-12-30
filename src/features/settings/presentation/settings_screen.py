from typing import ClassVar

from textual import getters
from textual.app import ComposeResult
from textual.binding import Binding, BindingType
from textual.containers import VerticalScroll
from textual.screen import Screen

from core.base_app.base_app import BaseApp
from shared.components import AppFooter, AppHeader, Panel

from .components.theme_picker import ThemePicker


class SettingsScreen(Screen):
    """Screen with the settings of the app."""

    app = getters.app(BaseApp)

    SUB_TITLE = "Settings"

    BINDINGS: ClassVar[list[BindingType]] = [
        Binding("t", "next_theme", "Change theme"),
        Binding("escape", "dismiss", "Back", key_display="q"),
    ]

    DEFAULT_CSS = """
    SettingsScreen {
        align: center top;
    }

    SettingsScreen #scroll {
        width: 100;
        max-width: 100%;
        height: 1fr;
        margin-top: 1;
        scrollbar-size-vertical: 1;
    }

    SettingsScreen Panel {
        margin-bottom: 1;
    }

    /* Small terminals, like 80x24 */
    SettingsScreen.-short Panel > .panel--body { padding: 0 2; }
    """

    def compose(self) -> ComposeResult:
        yield AppHeader()

        with VerticalScroll(id="scroll", can_focus=False):
            yield Panel(
                ThemePicker(), title="Theme · for the whole app", subtitle="q back"
            )

        yield AppFooter()

    def on_mount(self) -> None:
        self.query_one(ThemePicker).enter()

    # ── Handlers ──────────────────────────────────────────

    def action_next_theme(self) -> None:
        self.query_one(ThemePicker).choose_next()
