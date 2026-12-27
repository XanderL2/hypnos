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
    score = (
        1
        + (len(password) >= 8)
        + (len(password) >= 14)
        + (len(password) >= 20)
        + (kinds >= 3)
    )
    return min(score, 5)
