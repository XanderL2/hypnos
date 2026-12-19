from pathlib import Path


def short_path(folder: Path) -> str:
    """The folder as text, with your home folder written as `~`."""
    home = Path.home()
    if folder == home or home in folder.parents:
        return "~/" + str(folder.relative_to(home)).removeprefix(".")
    return str(folder)
