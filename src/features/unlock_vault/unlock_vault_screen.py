from textual.app import ComposeResult
from textual.containers import Horizontal
from textual.screen import Screen
from textual.widgets import Footer, Static

from shared.components import ActionButton, AppHeader, Dropdown, Field, Panel, PasswordInput


class UnlockVaultScreen(Screen):
    """Pantalla para abrir un baúl con la contraseña maestra."""

    DEFAULT_CSS = """
    UnlockVaultScreen {
        align: center middle;
    }

    UnlockVaultScreen #unlock-panel {
        width: 60;
    }

    UnlockVaultScreen #actions {
        height: auto;
    }

    UnlockVaultScreen #new-vault {
        margin-left: 2;
    }

    UnlockVaultScreen #key-file {
        width: 1fr;
        height: 3;
        content-align: right middle;
        color: $fg-muted;
    }
    """

    def compose(self) -> ComposeResult:
        yield AppHeader()

        with Panel(title="Abrir baúl", subtitle="KDBX 4", accent=True, id="unlock-panel"):
            yield Field(
                "Baúl",
                Dropdown(
                    [("~/vaults/personal.kdbx", "personal"), ("~/vaults/trabajo.kdbx", "trabajo")],
                    value="personal",
                    allow_blank=False,
                    id="vault",
                ),
            )
            yield Field("Contraseña maestra", PasswordInput(id="password"))

            with Horizontal(id="actions"):
                yield ActionButton("Desbloquear", variant="primary", id="unlock")
                yield ActionButton("Nuevo baúl", id="new-vault")
                yield Static("▬ archivo llave", id="key-file")

        yield Footer()

    def on_mount(self) -> None:
        self.query_one("#password", PasswordInput).focus()
