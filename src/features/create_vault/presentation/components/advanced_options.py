from textual.containers import Horizontal
from textual.widgets import Collapsible, Static

from core.vault import DEFAULT_GROUPS, Encryption
from shared.components import RadioGroup, Toggle

CIPHERS = {"ChaCha20": Encryption.CHA_CHA_20, "AES-256": Encryption.AES_256}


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

    AdvancedOptions #groups-setting {
        margin-top: 1;
    }

    AdvancedOptions .setting-label {
        width: 20;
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
            Horizontal(
                Static("Default groups", classes="setting-label"),
                Toggle(", ".join(DEFAULT_GROUPS), value=True, id="default-groups"),
                classes="setting",
                id="groups-setting",
            ),
            title="Advanced",
            collapsed=True,
            collapsed_symbol="▸",
            expanded_symbol="▾",
            **kwargs,
        )

    @property
    def encryption(self) -> Encryption:
        return CIPHERS[self.query_one("#cipher", RadioGroup).value]

    @property
    def wants_default_groups(self) -> bool:
        return self.query_one("#default-groups", Toggle).value
