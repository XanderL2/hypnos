import secrets
import string

SYMBOLS = "!@#$%^&*()-_=+[]{}?"
"""The usual ones: some websites refuse the others."""

SEQUENCES = ("abcdefghijklmnopqrstuvwxyz", "qwertyuiopasdfghjklzxcvbnm", "01234567890")


def generate_password(length: int = 25) -> str:
    """A random password with lower case, upper case, digits and symbols."""
    kinds = (string.ascii_lowercase, string.ascii_uppercase, string.digits, SYMBOLS)
    if length < len(kinds):
        raise ValueError(f"The password needs at least {len(kinds)} characters")

    # One of each kind, and the rest from all of them. Then mixed, to not know where each is.
    characters = [secrets.choice(kind) for kind in kinds]
    all_characters = "".join(kinds)
    characters += [
        secrets.choice(all_characters) for _ in range(length - len(characters))
    ]
    secrets.SystemRandom().shuffle(characters)

    return "".join(characters)


def password_strength(password: str) -> int:
    """Strength from 0 (empty) to 5 (very strong), from its length and kinds of characters."""

    if not password:
        return 0
    kinds = sum(
        [
            any(char.islower() for char in password),
            any(char.isupper() for char in password),
            any(char.isdigit() for char in password),
            any(not char.isalnum() for char in password),
        ]
    )
    length = _useful_length(password)
    score = 1 + (length >= 8) + (length >= 14) + (length >= 20) + (kinds >= 3)
    return min(score, 5)


def _useful_length(password: str) -> int:
    """Without what is easy to guess: many times the same characters, or `1234`."""
    text = password.lower()
    pieces = [text[start : start + 3] for start in range(len(text) - 2)]
    easy = [
        piece
        for piece in pieces
        if any(piece in row or piece[::-1] in row for row in SEQUENCES)
    ]
    return min(len(password) - len(easy), 2 * len(set(password)))
