from dataclasses import dataclass


@dataclass
class Identity:
    """Who the user is, for the usernames that the app will create. Each vault has its own."""

    name: str = ""
    email: str = ""
