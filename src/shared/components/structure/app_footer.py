from textual.app import ComposeResult
from textual.binding import Binding
from textual.screen import Screen
from textual.widget import Widget
from textual.widgets import Static

from ..inputs.text_input import TextInput


class _PromptInput(TextInput):
    """One-line text box used by the footer for search (/) and commands (:)."""

    DEFAULT_CSS = """
    _PromptInput {
        width: 1fr;
        height: 1;
        border: none;
        padding: 0;
        background: transparent;

        &:focus {
            border: none;
        }
    }
    """


class AppFooter(Widget):
    """Bottom bar: the current mode, the keys you can use now and the global keys on the right.

    The keys come from the active bindings that have `show=True`, so it updates by itself.
    `pinned` are the actions shown on the right side (for example close and quit).
    `hints` are the keys a screen shows while you are INSIDE a list, as (key, text), for example ("y", "Password").
    `status` is a short text on the right, before the pinned keys, for keys that need `esc` first while you type.
    It can also turn into a one-line prompt, like the bottom line of vim (see `open_prompt`).
    """

    DEFAULT_CSS = """
    AppFooter {
        dock: bottom;
        height: 1;
        layout: horizontal;
        background: $bg-bar;
        color: $fg-muted;

        & > #mode {
            width: auto;
            padding: 0 1;
            text-style: bold;
            color: $bg;
            background: $accent;
        }
        &.-inside > #mode {
            background: $success;
        }
        &.-search > #mode {
            background: $accent-secondary;
        }
        &.-command > #mode {
            background: $warning;
        }
        & > #keys {
            width: 1fr;
            padding: 0 2;
        }
        & > #status {
            width: auto;
            padding: 0 1;
        }
        & > #pinned-keys {
            width: auto;
            padding: 0 1;
        }
        & > #prompt-symbol {
            width: auto;
            padding: 0 0 0 2;
            color: $accent;
            text-style: bold;
        }
        & > #prompt-symbol, & > _PromptInput {
            display: none;
        }
        &.-prompt > #prompt-symbol, &.-prompt > _PromptInput {
            display: block;
        }
        &.-prompt > #keys, &.-prompt > #status, &.-prompt > #pinned-keys {
            display: none;
        }
    }
    """

    def __init__(
        self,
        pinned: tuple[str, ...] = ("dismiss", "quit"),
        hints: tuple[tuple[str, str], ...] = (),
        status: str = "",
        **kwargs,
    ) -> None:
        super().__init__(**kwargs)
        self.pinned = pinned
        self.hints = hints
        self.status = status

    def compose(self) -> ComposeResult:
        yield Static(id="mode")
        yield Static(id="keys")
        yield Static(id="status")
        yield Static(id="pinned-keys")
        yield Static(id="prompt-symbol")
        yield _PromptInput(id="prompt")

    def on_mount(self) -> None:
        self.screen.bindings_updated_signal.subscribe(self, self._update)
        self._update(self.screen)

    def on_unmount(self) -> None:
        self.screen.bindings_updated_signal.unsubscribe(self)

    @property
    def prompt_is_open(self) -> bool:
        return self.has_class("-prompt")

    def open_prompt(self, symbol: str) -> TextInput:
        """Show a text box after `symbol` (for example "/" or ":") and return it."""
        self.query_one("#prompt-symbol", Static).update(symbol)
        prompt = self.query_one("#prompt", _PromptInput)
        prompt.value = ""
        self.add_class("-prompt")
        return prompt

    def close_prompt(self) -> None:
        self.remove_class("-prompt")

    def _update(self, screen: Screen) -> None:
        if not self.children:  # the app closed while this window was opening
            return
        for mode in ("-inside", "-search", "-command"):
            self.set_class(screen.has_class(mode), mode)
        if screen.has_class("-command"):
            mode_name = "COMMAND"
        elif screen.has_class("-search"):
            mode_name = "SEARCH"
        elif screen.has_class("-inside"):
            mode_name = "INSIDE"
        else:
            mode_name = "NORMAL"
        self.query_one("#mode", Static).update(mode_name)

        bindings = [
            binding for binding in self._usable_bindings(screen) if binding.show
        ]
        keys = [binding for binding in bindings if binding.action not in self.pinned]
        pinned_keys = sorted(
            (binding for binding in bindings if binding.action in self.pinned),
            key=lambda binding: self.pinned.index(binding.action),
        )
        key_texts = self._format(keys)
        if (
            self.hints
            and screen.has_class("-inside")
            and not screen.has_class("-typing")
        ):
            key_texts = self._format_hints()
        self.query_one("#keys", Static).update(key_texts)
        self.query_one("#pinned-keys", Static).update(self._format(pinned_keys))
        is_typing = screen.has_class("-typing")
        esc = "[b $accent]esc[/] " if self.status and is_typing else ""
        self.query_one("#status", Static).update(esc + self.status)

    def _format_hints(self) -> str:
        first, *others = [f"[b $accent]{key}[/] {text}" for key, text in self.hints]
        return f"{first}  [$fg-faint]│[/]  " + "  ".join(others)

    def _format(self, bindings: list[Binding]) -> str:
        texts = []
        for binding in bindings:
            key = binding.key_display or self.app.get_key_display(binding)
            texts.append(f"[b $accent]{key}[/] {binding.description}")
        return "   ".join(texts)

    def _usable_bindings(self, screen: Screen) -> list[Binding]:
        """Bindings that work right now: one per key, priority bindings win.

        Like `screen.active_bindings`, but it also includes the app bindings on modal screens.
        """
        found: dict[str, Binding] = {}
        for namespace, bindings in screen._binding_chain:
            for key, binding in bindings:
                if not self.app._check_action_state(binding.action, namespace):
                    continue
                if key not in found or (binding.priority and not found[key].priority):
                    found[key] = binding
        return list(found.values())
