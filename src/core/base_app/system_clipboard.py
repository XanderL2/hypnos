import time

try:
    import copykitten
except ImportError:  # it has compiled parts, and not for all the computers
    copykitten = None


class SystemClipboard:
    """Copies a text, and removes it later if the user has not copied something else.

    The errors of copykitten are never raised: their report would show the password.
    """

    def __init__(self) -> None:
        self._copied_text: str | None = None
        self.clear_failed = False
        """True if our text is still there because the last `clear` could not remove it."""

    def copy(self, text: str) -> bool:
        """False if it can't be copied, for example in a server without desktop."""
        if copykitten is None:
            return False
        try:
            copykitten.copy(text)
        except Exception:  # noqa: BLE001
            return (
                False  # what was copied before is not forgotten: it can still be there
            )
        self._copied_text = text
        return True

    def clear(self, attempts: int = 1) -> bool:
        """False if it is worth trying again later: another program can be using it."""
        for attempt in range(attempts):
            if attempt:
                time.sleep(0.1)
            if self._try_to_clear():
                return True
        return False

    def _try_to_clear(self) -> bool:
        self.clear_failed = False
        if copykitten is None or self._copied_text is None:
            return True

        try:
            # By lines, because some systems write the end of the lines in another way
            is_ours = copykitten.paste().splitlines() == self._copied_text.splitlines()
        except Exception:  # noqa: BLE001
            return False  # busy, empty or with an image: the error is the same

        if is_ours:
            try:
                copykitten.clear()
            except Exception:  # noqa: BLE001
                self.clear_failed = True
                return False
        self._copied_text = None
        return True
