from pathlib import Path


def short_path(folder: Path) -> str:
    """The folder as text, with your home folder written as `~`."""
    home = Path.home()
    if folder == home:
        return "~/"
    if home in folder.parents:
        return f"~/{folder.relative_to(home).as_posix()}"
    return str(folder)
