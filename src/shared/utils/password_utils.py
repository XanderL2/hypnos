import secrets
import string

SYMBOLS = "!@#$%^&*()-_=+[]{}?"
"""The usual ones: some websites refuse the others."""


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
