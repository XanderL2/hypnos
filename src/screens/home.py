from textual.app import ComposeResult
from textual.screen import Screen
from textual.widgets import Footer

from shared.components.header import AppHeader
from features.unlock_vault import UnlockPanel


class HomeScreen(Screen):

    def compose(self) -> ComposeResult:
        yield AppHeader()
        yield UnlockPanel()
        yield Footer()
