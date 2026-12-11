from textual.app import ComposeResult
from textual.containers import Horizontal, Vertical
from textual.screen import Screen
from textual.widgets import Footer, Static

from shared.components import ActionButton, AppHeader, Dropdown, Field, Panel, PasswordInput

LOGO = """\
╔═╗ ╔═╗ ╔═╗ ╔═╗
║ ║ ║ ║ ║ ║ ║ ║
╚═╝ ╚═╝ ╚═╝ ╚═╝"""

RECENT_VAULTS = [
    ("personal.kdbx", "~/vaults · 2 h ago · 142 entries"),
    ("work.kdbx", "~/Sync · yesterday · 58 entries"),
    ("servers.kdbx", "~/ops · 6 days ago · 23 entries"),
]


class UnlockVaultScreen(Screen):
    """Screen to open a vault with the master password."""

    TITLE = "MyApp"
    SUB_TITLE = "Unlock Vault"

    DEFAULT_CSS = """
    UnlockVaultScreen {
        align: center middle;
    }

    UnlockVaultScreen #content {
        width: auto;
        height: auto;
    }

    UnlockVaultScreen #logo {
        width: 100%;
        content-align: center middle;
        color: $accent;
        text-style: bold;
    }

    UnlockVaultScreen #tagline {
        width: 100%;
        content-align: center middle;
        color: $fg-muted;
        margin: 1 0 2 0;
    }

    UnlockVaultScreen #panels {
        width: auto;
        height: auto;
    }

    UnlockVaultScreen #unlock-panel {
        width: 60;
    }

    UnlockVaultScreen #recent-panel {
        width: 44;
        height: 100%;
        margin-left: 3;
    }

    UnlockVaultScreen #recent-panel > .panel--body {
        height: 100%;
        padding: 1;
    }

    UnlockVaultScreen .recent {
        padding: 0 1;
        margin-bottom: 1;
        border-left: outer transparent;
    }

    UnlockVaultScreen .recent.-selected {
        background: $bg-selected;
        border-left: outer $accent;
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

    UnlockVaultScreen #security-info {
        width: 100%;
        content-align: center middle;
        color: $fg-muted;
        margin-top: 2;
    }
    """

    def compose(self) -> ComposeResult:
        yield AppHeader()

        with Vertical(id="content"):
            yield Static(LOGO, id="logo")
            yield Static("secrets that make no noise", id="tagline")

            with Horizontal(id="panels"):
                with Panel(title="Open vault", subtitle="KDBX 4", accent=True, id="unlock-panel"):
                    yield Field(
                        "Vault",
                        Dropdown(
                            [("~/vaults/personal.kdbx", "personal"), ("~/vaults/work.kdbx", "work")],
                            value="personal",
                            allow_blank=False,
                            id="vault",
                        ),
                    )
                    yield Field("Master password", PasswordInput(id="password"))

                    with Horizontal(id="actions"):
                        yield ActionButton("Unlock", variant="primary", id="unlock")
                        yield ActionButton("New vault", id="new-vault")
                        yield Static("▬ key file", id="key-file")

                with Panel(title="Recent", id="recent-panel"):
                    for index, (name, detail) in enumerate(RECENT_VAULTS):
                        recent = Static(f"[b]{name}[/b]\n[$fg-muted]{detail}[/]", classes="recent")
                        recent.set_class(index == 0, "-selected")
                        yield recent

            yield Static("Locks after 5 min of inactivity", id="security-info")

        yield Footer()

    def on_mount(self) -> None:
        self.query_one("#password", PasswordInput).focus()
