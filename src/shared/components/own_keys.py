from textual import events
from textual.widget import Widget


async def run_own_key(widget: Widget, event: events.Key) -> bool:
    """Run now the action that the widget has for this key. False if it has none.

    Textual sends keys like backspace or enter up to the app to run them, so a `^s`
    pressed just after them would save before.
    """
    for binding in widget._bindings.key_to_bindings.get(event.key, ()):
        if binding.priority:
            continue
        if await widget.app.run_action(binding.action, widget):
            event.stop()
            event.prevent_default()
            return True
    return False
