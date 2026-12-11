from textual.app import ComposeResult
from textual.binding import Binding
from textual.screen import Screen
from textual.widget import Widget
from textual.widgets import Static


class AppFooter(Widget):
    """Bottom bar: the current mode, the keys you can use now and the global keys on the right.

    The keys come from the active bindings that have `show=True`, so it updates by itself.
    `pinned` are the actions shown on the right side (for example the palette and quit).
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
        & > #keys {
            width: 1fr;
            padding: 0 2;
        }
        & > #pinned-keys {
            width: auto;
            padding: 0 1;
        }
    }
    """

    def __init__(self, pinned: tuple[str, ...] = ("open_palette", "quit"), **kwargs) -> None:
        super().__init__(**kwargs)
        self.pinned = pinned

    def compose(self) -> ComposeResult:
        yield Static(id="mode")
        yield Static(id="keys")
        yield Static(id="pinned-keys")

    def on_mount(self) -> None:
        self.screen.bindings_updated_signal.subscribe(self, self._update)
        self._update(self.screen)

    def on_unmount(self) -> None:
        self.screen.bindings_updated_signal.unsubscribe(self)

    def _update(self, screen: Screen) -> None:
        inside = screen.has_class("-inside")
        self.set_class(inside, "-inside")
        self.query_one("#mode", Static).update("INSIDE" if inside else "NORMAL")

        bindings = [binding for binding in self._usable_bindings(screen) if binding.show]
        keys = [binding for binding in bindings if binding.action not in self.pinned]
        pinned_keys = sorted(
            (binding for binding in bindings if binding.action in self.pinned),
            key=lambda binding: self.pinned.index(binding.action),
        )
        self.query_one("#keys", Static).update(self._format(keys))
        self.query_one("#pinned-keys", Static).update(self._format(pinned_keys))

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
