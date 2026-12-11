from textual.app import ComposeResult
from textual.containers import Horizontal, Vertical
from textual.widgets import Static

from shared.components import ActionButton, Dropdown, Field, Panel, PasswordInput


class UnlockPanel(Vertical):
    """Panel para abrir un baúl con la contraseña maestra."""

    DEFAULT_CSS = """
    UnlockPanel {
        height: auto;
    }

    UnlockPanel #actions {
        height: auto;
    }

    UnlockPanel #new-vault {
        margin-left: 2;
    }

    UnlockPanel #key-file {
        width: 1fr;
        height: 3;
        content-align: right middle;
        color: $fg-muted;
    }
    """

    def compose(self) -> ComposeResult:
        with Panel(title="Abrir baúl", subtitle="KDBX 4", accent=True):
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

    def on_mount(self) -> None:
        self.query_one("#password", PasswordInput).focus()
