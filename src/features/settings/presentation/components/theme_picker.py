from functools import partial

from textual import getters
from textual.app import ComposeResult
from textual.containers import Horizontal

from core.app_data import ThemeName
from core.base_app.base_app import BaseApp
from shared.themes import THEMES

from .theme_card import ThemeCard

LABELS = {
    ThemeName.HUSH: "Dark",
    ThemeName.NORD: "Nord",
    ThemeName.DRACULA: "Dracula",
    ThemeName.HUSH_LIGHT: "Light",
}


class ThemePicker(Horizontal):
    """Smart component: one card for each theme. The chosen one changes the app at once."""

    DEFAULT_CSS = """
    ThemePicker {
        height: auto;
    }

    ThemePicker > ThemeCard {
        width: 1fr;
        margin-right: 1;
    }

    ThemePicker > ThemeCard:last-of-type {
        margin-right: 0;
    }
    """

    app = getters.app(BaseApp)

    def compose(self) -> ComposeResult:
        for theme in THEMES:
            name = ThemeName(theme.name)
            yield ThemeCard(theme, LABELS[name], partial(self.app.change_theme, name))

    def on_mount(self) -> None:
        self.watch(self.app, "theme", self._show_chosen)

    def _show_chosen(self, theme_name: str) -> None:
        for card in self.query(ThemeCard):
            card.show_chosen(card.theme_name == theme_name)

    def enter(self) -> None:
        """Put the focus on the chosen theme."""
        for card in self.query(ThemeCard):
            if card.theme_name == self.app.theme:
                card.focus()

    def choose_next(self) -> None:
        names = list(ThemeName)
        position = names.index(ThemeName(self.app.theme))
        self.app.change_theme(names[(position + 1) % len(names)])
        self.enter()
