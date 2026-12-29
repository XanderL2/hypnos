import unicodedata


def has_control_characters(text: str) -> bool:
    """True if the text has invisible characters that a vault can not save (a tab is fine)."""
    return any(
        character in "\ufffe\uffff"
        or unicodedata.category(character) in ("Cc", "Cs")
        and character not in "\t\n\r"
        for character in text
    )
