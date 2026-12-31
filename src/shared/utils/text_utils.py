import unicodedata

BLANK_LETTERS = "\u115f\u1160\u2800\u3164\uffa0"
"""Characters that count as letters or symbols, but nothing is seen."""

DIRECTION_MARKS = "\u202a\u202b\u202c\u202d\u202e\u2066\u2067\u2068\u2069"
"""They change the order of the letters on the screen: a name can look like another one."""

CONTROL_CHARACTERS = {
    code: "\ufffd"
    for code in (*range(32), *range(127, 160), *map(ord, DIRECTION_MARKS))
    if chr(code) not in "\t\n"
}
"""What is drawn in the place of the characters that can deceive you."""


def visible_text(text: str) -> str:
    """The text without the characters that nobody can see."""
    return "".join(
        character
        for character in text
        if character not in BLANK_LETTERS and unicodedata.category(character) != "Cf"
    ).strip()


def printable(text: str) -> str:
    """The text to draw it: the terminal could obey the control characters of another program."""
    return text.translate(CONTROL_CHARACTERS)


def has_control_characters(text: str) -> bool:
    """True if the text has invisible characters that a vault can not save (a tab is fine)."""
    return any(
        character in "\ufffe\uffff"
        or unicodedata.category(character) in ("Cc", "Cs")
        and character not in "\t\n\r"
        for character in text
    )
