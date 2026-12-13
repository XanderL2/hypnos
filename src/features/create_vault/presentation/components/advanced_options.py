from textual.containers import Horizontal
from textual.widgets import Collapsible, Static

from core.vault import ENCRYPTION
from shared.components import RadioGroup

CIPHERS = {"ChaCha20": ENCRYPTION.CHA_CHA_20, "AES-256": ENCRYPTION.AES_256}


class AdvancedOptions(Collapsible):
    """Closed "Advanced" section with options most people don't need to change, like the cipher."""

    DEFAULT_CSS = """
    AdvancedOptions {
        background: transparent;
        border: none;
        padding: 0;
        margin: 0 0 1 0;

        & > CollapsibleTitle {
            padding: 0;
            color: $fg-secondary;
            background: transparent;

            &:hover {
                background: transparent;
                color: $fg;
            }
            &:focus {
                background: transparent;
                color: $accent;
                text-style: underline;
            }
        }
        & > Contents {
            margin: 1 0 0 1;
            padding: 0 0 0 2;
            border-left: solid $line-border;
        }
    }

    AdvancedOptions .setting {
        height: 1;
    }

    AdvancedOptions .setting-label {
        width: auto;
        margin-right: 3;
        height: 100%;
        content-align: left middle;
        color: $fg-muted;
    }
    """

    def __init__(self, **kwargs) -> None:
        super().__init__(
            Horizontal(
                Static("Cipher", classes="setting-label"),
                RadioGroup(*CIPHERS, id="cipher"),
                classes="setting",
            ),
            title="Advanced",
            collapsed=True,
            collapsed_symbol="▸",
            expanded_symbol="▾",
            **kwargs,
        )

    @property
    def encryption(self) -> ENCRYPTION:
        return CIPHERS[self.query_one("#cipher", RadioGroup).value]
