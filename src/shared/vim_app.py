import asyncio
from contextlib import suppress
from typing import ClassVar

from textual import events
from textual._callback import invoke
from textual.app import App
from textual.await_complete import AwaitComplete
from textual.binding import Binding, BindingsMap, BindingType
from textual.errors import NoWidget
from textual.timer import Timer
from textual.widget import Widget
from textual.widgets import (
    Button,
    Input,
    ListItem,
    ListView,
    Select,
    Static,
    Switch,
    TextArea,
)

from shared.components import AppFooter, Field

KEY_NAMES = {"!": "exclamation_mark", "?": "question_mark", ":": "colon", "/": "slash"}
"""Textual's name for keys that are not letters."""


class VimApp(App):
    """App you can move through with the keyboard, like in vim.

    Modes (shown in the footer):
    - NORMAL: j/k move the focus, enter goes inside the focused element, keys run shortcuts.
    - INSIDE: keys go to the element (type, move in a list...), esc goes back out.
    - SEARCH: after `/`, type a text and press enter to jump to it. Then n / N jump to the next / previous match.
    - COMMAND: after `:`, type a command (w, set, q, q!...) and press enter.

    Shortcuts can be several keys in a row, like `gg` or `dd`: see `KEY_SEQUENCES`.
    """

    ENABLE_COMMAND_PALETTE = False

    BINDINGS: ClassVar[list[BindingType]] = [
        Binding("enter", "enter_item", "Enter", key_display="enter", priority=True),
        Binding("j", "focus_next_item", "Move focus", key_display="j k", priority=True),
        Binding("k", "focus_previous_item", "Move focus", show=False, priority=True),
        Binding("escape", "leave_item", "Leave", priority=True),
        Binding("ctrl+q", "quit", "Quit", key_display="q!", priority=True),
    ]

    KEY_SEQUENCES: ClassVar[dict[str, str]] = {
        "gg": "go_top",
        "G": "go_bottom",
        "/": "search",
        "n": "search_next",
        "N": "search_previous",
        ":": "command_mode",
        "q": "close",
        "q!": "quit",
    }
    """Keys typed in normal mode and the action they run. Subclasses can add more."""

    KEY_HINTS: ClassVar[dict[str, str]] = {"/": "Search"}
    """Keys from `KEY_SEQUENCES` shown in the footer, with their text."""

    PROMPT_COMMANDS: ClassVar[dict[str, str]] = {
        "q": "close",
        "q!": "quit",
        "quit": "quit",
    }
    """Commands you can type after `:` and the action they run. Subclasses can add more."""

    NORMAL_MODE_ACTIONS: ClassVar[set[str]] = {
        "focus_next_item",
        "focus_previous_item",
        "enter_item",
    }
    """Actions that only work in normal mode. Add yours here (for example single-letter shortcuts)."""

    SEQUENCE_TIMEOUT = 0.5
    """Seconds to wait for the next key of a sequence (like the second `g` of `gg`)."""

    ANSWER_TIMEOUT = 2
    """The most seconds that a key waits for the answer to the one before."""

    def __init__(self) -> None:
        super().__init__()
        self._editing: Widget | None = None
        self._typed_keys = ""
        self._sequence_timer: Timer | None = None
        self._prompt: str | None = None
        self._prompt_input: Input | None = None
        self._focus_before_prompt: Widget | None = None
        self._last_search = ""
        self._pressed_row: ListItem | None = None
        self._add_sequence_bindings()

    # ── Order of the keys and the mouse ────────────────────────────────

    # Textual does some things a bit later, but the shortcuts run at once. Without this,
    # a fast `y` could copy the password of the row that was selected before.

    async def on_event(self, event: events.Event) -> None:
        if not isinstance(event, events.InputEvent) or event.is_forwarded:
            await super().on_event(event)
            return

        is_enter = isinstance(event, events.Key) and event.key == "enter"
        is_text = isinstance(event, (events.Key, events.Paste)) and self.is_typing()
        if (
            isinstance(event, events.Key)
            and not is_text
            and await self._ends_sequence(event)
        ):
            return
        target = self.focused if is_text or is_enter else None

        if is_text and is_enter and self._is_footer_prompt(target):
            await self._submit_prompt()
            return
        if isinstance(event, events.MouseDown):
            self._pressed_row = self._row_at(event)

        await super().on_event(event)

        if isinstance(event, events.MouseUp):
            self._select_clicked_row(event)
            target = self._button_at(event)
        if target is not None and (is_text or isinstance(target, Button)):
            await self._wait_for(target, and_its_screen=is_text and is_enter)

    def _row_at(self, event: events.MouseEvent) -> ListItem | None:
        try:
            widget, _ = self.get_widget_at(event.x, event.y)
        except NoWidget:
            return None
        rows = [row for row in widget.ancestors_with_self if isinstance(row, ListItem)]
        return rows[0] if rows else None

    def _select_clicked_row(self, event: events.MouseUp) -> None:
        row, self._pressed_row = self._pressed_row, None
        if row is None or row is not self._row_at(event):
            return
        if isinstance(row.parent, ListView):
            row.parent.index = row.parent.children.index(row)

    def _button_at(self, event: events.MouseEvent) -> Button | None:
        try:
            widget, _ = self.get_widget_at(event.x, event.y)
        except NoWidget:
            return None
        return widget if isinstance(widget, Button) else None

    async def _wait_for(self, widget: Widget, and_its_screen: bool) -> None:
        """Until it has the key, so a `^s` or an `esc` just after it doesn't lose the text.

        With `and_its_screen`, also until the screen has answered to its enter: it has
        saved the form, or it has the results of the search.
        """
        path = [widget]
        if and_its_screen:
            # A text box answers with a message to itself, that goes up to the screen one
            # parent at a time. We go behind it, so the box is twice
            path += widget.ancestors_with_self[:-1]
        finished = asyncio.Event()

        def go_up() -> None:
            while path:
                if path.pop(0).call_later(go_up):  # False if it is closed
                    return
            finished.set()

        go_up()
        with suppress(TimeoutError):
            await asyncio.wait_for(finished.wait(), self.ANSWER_TIMEOUT)

    # ── Modes ──────────────────────────────────────────────────────────

    def start_editing(self, widget: Widget) -> None:
        """Focus a widget and go inside it, as if you had pressed enter on it."""
        widget.screen.set_focus(widget)  # `focus()` would miss the next key
        widget.scroll_visible(animate=False)  # it could have the focus already
        self._editing = widget
        self._update_mode()

    def is_editing(self) -> bool:
        """True while you are inside an element (typing, moving in a list...)."""
        if self._open_dropdown():
            return True
        focused = self.focused
        if focused is None or self._editing is None:
            return False
        return focused is self._editing or self._editing in focused.ancestors

    def is_typing(self) -> bool:
        """True while the keys are being typed as text (or a dropdown is open)."""
        return self._open_dropdown() is not None or (
            self.is_editing() and isinstance(self.focused, (Input, TextArea))
        )

    def check_action(self, action: str, parameters: tuple[object, ...]) -> bool | None:
        if action == "leave_item":
            return self.is_editing()
        if action in self.NORMAL_MODE_ACTIONS and self.is_editing():
            return False
        if action == "enter_item":
            return isinstance(self.focused, (Input, TextArea, ListView, Select))
        return not (action in ("vim_key", "quit") and self.is_typing())

    def action_enter_item(self) -> None:
        self._editing = self.focused
        if isinstance(self.focused, Select):
            self.focused.action_show_overlay()
        self._update_mode()

    def action_leave_item(self) -> None:
        if self._prompt is not None:
            self._close_prompt()
            return
        dropdown = self._open_dropdown()
        if dropdown is not None:
            dropdown.expanded = False
            dropdown.focus()
        self._editing = None
        self.screen.remove_class("-inside")  # now, for a window that opens just after
        self._update_mode()

    def on_descendant_focus(self) -> None:
        self._update_mode()

    def on_descendant_blur(self, event: events.DescendantBlur) -> None:
        """Close the prompt if the focus goes to another element (with tab or the mouse)."""
        if (
            event.widget is self._prompt_input
            and self.focused is not None
            and self.focused is not self._prompt_input
        ):
            self._close_prompt(focus_back=False)

    def _update_mode(self) -> None:
        def update() -> None:
            editing = self.is_editing()
            self.screen.set_class(editing, "-inside")
            self.screen.set_class(self.is_typing(), "-typing")
            self.screen.set_class(editing and self._prompt == "/", "-search")
            self.screen.set_class(editing and self._prompt == ":", "-command")
            self.screen.refresh_bindings()

        self.call_after_refresh(update)

    def _open_dropdown(self) -> Select | None:
        """The dropdown that has its list open now, if there is one."""
        focused = self.focused
        while focused is not None:
            if isinstance(focused, Select):
                return focused if focused.expanded else None
            focused = focused.parent
        return None

    # ── Key sequences (gg, dd, q!...) ──────────────────────────────────

    def _add_sequence_bindings(self) -> None:
        keys = {key for sequence in self.KEY_SEQUENCES for key in sequence}
        bindings = [
            Binding(
                KEY_NAMES.get(key, key),
                f"vim_key({key!r})",
                self.KEY_HINTS.get(key, ""),
                show=key in self.KEY_HINTS,
                key_display=key,
                priority=True,
            )
            for key in sorted(keys)
        ]
        self._bindings = BindingsMap.merge([self._bindings, BindingsMap(bindings)])
        self._bindings.key_to_bindings["ctrl+q"] = [
            binding
            for binding in self._bindings.key_to_bindings["ctrl+q"]
            if binding.key_display
        ]

    async def action_vim_key(self, key: str) -> None:
        self._stop_sequence_timer()

        typed = self._typed_keys + key
        if not self._is_start_of_sequence(typed):
            screen = self.screen
            await self._run_typed_keys()
            if self.screen is not screen:
                return  # `q` twice: the second one was for the window that has just closed
            typed = key
        self._typed_keys = typed

        longer_exists = any(
            len(sequence) > len(typed)
            for sequence in self._sequences_starting_with(typed)
        )
        if typed in self.KEY_SEQUENCES and not longer_exists:
            self._typed_keys = ""
            await self.run_action(self.KEY_SEQUENCES[typed])
        elif typed in self.KEY_SEQUENCES:
            self._sequence_timer = self.set_timer(
                self.SEQUENCE_TIMEOUT, self._run_typed_keys
            )
        elif longer_exists:
            self._sequence_timer = self.set_timer(
                self.SEQUENCE_TIMEOUT, self._forget_typed_keys
            )
        else:
            self._typed_keys = ""

    def _sequences_starting_with(self, typed: str) -> list[str]:
        return [
            sequence for sequence in self.KEY_SEQUENCES if sequence.startswith(typed)
        ]

    def _is_start_of_sequence(self, typed: str) -> bool:
        return bool(self._sequences_starting_with(typed))

    async def _run_typed_keys(self) -> None:
        """Run the keys that were waiting for the next one, like `q` (it could be `q!`)."""
        self._stop_sequence_timer()
        typed, self._typed_keys = self._typed_keys, ""
        if typed in self.KEY_SEQUENCES:
            await self.run_action(self.KEY_SEQUENCES[typed])

    async def _ends_sequence(self, event: events.Key) -> bool:
        """Any other key ends the sequence: `d j d` is not `dd`. True if the key is used up."""
        all_keys = {key for sequence in self.KEY_SEQUENCES for key in sequence}
        if not self._typed_keys or event.character in all_keys:
            return False
        screen = self.screen
        await self._run_typed_keys()
        return event.key == "escape" and self.screen is not screen  # closed by the `q`

    def _forget_typed_keys(self) -> None:
        self._stop_sequence_timer()
        self._typed_keys = ""

    def _stop_sequence_timer(self) -> None:
        if self._sequence_timer is not None:
            self._sequence_timer.stop()
            self._sequence_timer = None

    # ── Navigation ─────────────────────────────────────────────────────

    def action_focus_next_item(self) -> None:
        if self._only_scrolls():
            self.screen.scroll_down(animate=False)
        else:
            self.screen.focus_next()

    def action_focus_previous_item(self) -> None:
        if self._only_scrolls():
            self.screen.scroll_up(animate=False)
        else:
            self.screen.focus_previous()

    def _only_scrolls(self) -> bool:
        """True if the screen is too long and has nothing to move between, like the help."""
        return self.screen.max_scroll_y > 0 and len(self.screen.focus_chain) <= 1

    def action_go_top(self) -> None:
        self._go_to_end(first=True)

    def action_go_bottom(self) -> None:
        self._go_to_end(first=False)

    def _go_to_end(self, first: bool) -> None:
        focused = self.focused
        if isinstance(focused, ListView) and self.is_editing() and len(focused):
            focused.index = 0 if first else len(focused) - 1
            return
        focus_chain = self.screen.focus_chain
        if focus_chain and not self._only_scrolls():
            (focus_chain[0] if first else focus_chain[-1]).focus()
        elif first:
            self.screen.scroll_home()
        else:
            self.screen.scroll_end()

    def action_close(self) -> None:
        if self.screen.is_modal:
            self.screen.dismiss()
        elif len(self.screen_stack) > 2:
            self.pop_screen()

    def pop_screen(self) -> AwaitComplete:
        """Close the screen and forget its elements: they can have passwords inside."""
        self._editing = None
        self._prompt = None
        self._prompt_input = None
        self._focus_before_prompt = None
        self._forget_typed_keys()

        closing = super().pop_screen()
        if self.screen.has_class("-inside") and isinstance(
            self.screen.focused, ListView
        ):
            self._editing = self.screen.focused  # go back inside the same list
        self._update_mode()
        return closing

    # ── Features that each component or screen can offer ───────────────

    async def action_feature(self, name: str, label: str) -> None:
        """Run `action_<name>` of the closest one that has it, or say it is not available here.

        It looks in the focused element, then in the components around it and last in the screen.
        So the same key can do different things: `dd` deletes a group or an entry.
        """
        focused = self.focused
        # Not `if focused`: an empty list counts as False
        places = [self.screen] if focused is None else focused.ancestors_with_self
        for place in places:
            method = getattr(place, f"action_{name}", None)
            if method is not None:
                screen = self.screen
                await invoke(method)
                if self.screen is not screen:  # the next keys are for the new window
                    await self._wait_for(self.screen, and_its_screen=False)
                return
        self.notify(f"{label}: not available here.", severity="warning")

    # ── Prompt at the bottom: search (/) and commands (:) ─────────────

    def action_search(self) -> None:
        own_input = getattr(self.screen, "search_input", None)
        if own_input is not None:
            self._prompt = "/"
            prompt_input: Input = own_input()
            self._prompt_input = prompt_input
            self.start_editing(prompt_input)
            return
        self._open_prompt("/")

    def action_command_mode(self) -> None:
        self._open_prompt(":")

    def _open_prompt(self, symbol: str) -> None:
        footer = self._footer()
        if footer is None:
            return
        self._prompt = symbol
        self._focus_before_prompt = self.focused
        self._prompt_input = footer.open_prompt(symbol)
        self.start_editing(self._prompt_input)

    def _close_prompt(self, focus_back: bool = True) -> None:
        footer = self._footer()
        if footer is not None and footer.prompt_is_open:
            footer.close_prompt()
            if focus_back:
                if (
                    self._focus_before_prompt is not None
                    and self._focus_before_prompt.is_attached
                ):
                    self._focus_before_prompt.focus()
                else:
                    self.screen.set_focus(None)
        self._prompt = None
        self._prompt_input = None
        self._editing = None
        self._update_mode()

    def _footer(self) -> AppFooter | None:
        footers = self.screen.query(AppFooter)
        return footers.first() if footers else None

    def _is_footer_prompt(self, widget: Widget) -> bool:
        footer = self._footer()
        return (
            footer is not None
            and footer.prompt_is_open
            and widget is self._prompt_input
            and footer in widget.ancestors
        )

    async def _submit_prompt(self) -> None:
        """Enter in the prompt of the footer."""
        symbol = self._prompt
        text = self._prompt_input.value.strip() if self._prompt_input else ""
        self._close_prompt()
        if symbol == "/":
            self._last_search = text
            self._jump_to_match(forward=True, from_start=True)
        else:
            await self._run_command(text)

    async def _run_command(self, text: str) -> None:
        if not text:
            return
        action = self.PROMPT_COMMANDS.get(text)
        if action is None:
            self.notify(f"Unknown command: {text}", severity="error", markup=False)
        else:
            await self.run_action(action)

    # ── Search ─────────────────────────────────────────────────────────

    def action_search_next(self) -> None:
        self._jump_to_match(forward=True)

    def action_search_previous(self) -> None:
        self._jump_to_match(forward=False)

    def _jump_to_match(self, forward: bool, from_start: bool = False) -> None:
        if not self._last_search:
            return
        matches = self._find_matches(self._last_search)
        if not matches:
            self.notify(
                f"Not found: {self._last_search}", severity="warning", markup=False
            )
            return

        focused = self.focused
        focused_row = focused.index if isinstance(focused, ListView) else None
        position = None
        if focused is not None and (focused, focused_row) in matches:
            position = matches.index((focused, focused_row))
        if from_start or position is None:
            target = matches[0] if forward else matches[-1]
        else:
            target = matches[(position + (1 if forward else -1)) % len(matches)]

        widget, row = target
        widget.focus()
        if isinstance(widget, ListView):
            widget.index = row

    def _find_matches(self, text: str) -> list[tuple[Widget, int | None]]:
        """Focusable elements (and list rows) whose text contains `text`."""
        text = text.lower()
        matches: list[tuple[Widget, int | None]] = []
        for widget in self.screen.focus_chain:
            if isinstance(widget, ListView):
                for row, item in enumerate(widget.children):
                    if text in self._text_of(item).lower():
                        matches.append((widget, row))
            elif text in self._text_of(widget).lower():
                matches.append((widget, None))
        return matches

    def _text_of(self, widget: Widget) -> str:
        """Text you can search for: the element's own text plus the label of its `Field`."""
        labels = [field.label for field in widget.ancestors if isinstance(field, Field)]
        return " ".join([self._own_text(widget), *labels])

    def _own_text(self, widget: Widget) -> str:
        if isinstance(widget, Button):
            return str(widget.label)
        if isinstance(widget, (Input, TextArea)):
            return str(widget.placeholder)
        if isinstance(widget, Switch) and isinstance(widget.parent, Widget):
            widget = widget.parent
        if isinstance(widget, Static):
            return str(widget.render())
        return " ".join(str(static.render()) for static in widget.query(Static))
