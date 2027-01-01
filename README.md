<div align="center">

# Hypnos

**A password manager for your terminal, inspired by Vim and compatible with KeePass.**

[![CI](https://github.com/XanderL2/hypnos/actions/workflows/ci.yaml/badge.svg)](https://github.com/XanderL2/hypnos/actions/workflows/ci.yaml)
![Python 3.13](https://img.shields.io/badge/python-3.13-blue)
![Linux, macOS and Windows](https://img.shields.io/badge/system-Linux%20%7C%20macOS%20%7C%20Windows-lightgrey)

<!-- ![The vault browser of Hypnos](docs/images/browser.png) -->

</div>

Hypnos keeps your passwords in an encrypted `.kdbx` file on your computer. It is the same format as KeePass, so you can open your vault with KeePassXC and other apps too. There is no account, no server and no cloud.

## Features

- **KeePass vaults:** create and open `.kdbx` files, with AES-256 or ChaCha20.
- **Inspired by Vim:** move with `j` and `k`, delete with `dd`, search with `/` and save with `:w`. The mouse works too.
- **Groups and entries:** with username, password, URL, notes and expiry date.
- **Password generator:** strong random passwords with one shortcut.
- **Search:** find any entry of the vault.
- **Recycle bin:** restore what you deleted by mistake.
- **Themes:** Hush, Nord, Dracula and Hush Light.

<!--
| Unlock | Edit an entry |
| --- | --- |
| ![Unlock screen](docs/images/unlock.png) | ![Window to edit an entry](docs/images/edit.png) |
-->

## Security

- The vault **locks itself after 5 minutes** without keys or mouse.
- Copied passwords and usernames **leave the clipboard after 20 seconds**.
- If another program changed the vault, Hypnos **does not overwrite it**.
- Passwords and notes are hidden until you ask to see them.
- Your master password is never saved. **If you forget it, nobody can open your vault.**

Hypnos can't protect you if there is a virus on your computer. It does not support key files yet.

## Installation

You don't need Python. Download the file for your system from the [releases page](https://github.com/XanderL2/hypnos/releases):

| System | File |
| --- | --- |
| Linux (x64) | `hypnos-Linux-X64.tar.gz` |
| macOS (Apple Silicon) | `hypnos-macOS-ARM64.tar.gz` |
| Windows (x64) | `hypnos-Windows-X64.tar.gz` |

To check your download, compare its SHA-256 with the one in `checksums.txt`.

### Linux and macOS

Run this in the folder of the download. On Linux, change the name of the file:

```bash
tar -xzf hypnos-macOS-ARM64.tar.gz
sudo mkdir -p /opt /usr/local/bin
sudo mv hypnos /opt/hypnos
sudo ln -s /opt/hypnos/hypnos /usr/local/bin/hypnos
```

On macOS, the app is not signed by Apple, so the system blocks it. After you check the SHA-256, allow it:

```bash
sudo xattr -dr com.apple.quarantine /opt/hypnos
```

Now run `hypnos` from any folder. The first time can be slow on macOS, because the system checks the app.

### Windows

```powershell
tar -xzf hypnos-Windows-X64.tar.gz
.\hypnos\hypnos.exe
```

To run it from any folder, add the `hypnos` folder to your `Path`.

## First steps

1. Open Hypnos and create a vault, or write the path of one that you already have.
2. Press `O` to create a group and `o` to create an entry.
3. Press `y` to copy the password of the selected entry.
4. Press `?` to see all the shortcuts.

## Shortcuts

The keyboard is based on Vim. There are two modes, and the bar at the bottom shows the current one:

- **NORMAL:** the keys are shortcuts.
- **INSIDE:** you write in a text box. Press `esc` to go back to NORMAL.

| Key | Action |
| --- | --- |
| `j` `k` | Move down / up |
| `enter` / `esc` | Go inside / leave |
| `gg` `G` | Top / bottom |
| `/` | Search |
| `o` `O` | New entry / new group |
| `i` | Edit the entry |
| `r` | Rename the group |
| `y` `Y` | Copy the password / the username |
| `v` `V` | Show or hide the notes / the password |
| `dd` | Delete |
| `0` | Open the recycle bin |
| `ctrl+g` | New random password, in the entry window |
| `ctrl+l` | Lock the vault |
| `:set` | Settings |
| `?` | Help |
| `q` `:q!` | Close / quit |

## Development

You need Python 3.13.

```bash
git clone https://github.com/XanderL2/hypnos.git
cd hypnos
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
```

### Run the app

```bash
# Normal mode
python src/main.py

# Development mode
textual run --dev src/main.py

# Textual console (use a second terminal)
textual console
```

### Project structure

```
src/
├── core/       # The app, the vault file and the saved settings
├── features/   # One folder for each part: entries, groups, recycle bin...
├── shared/     # Components, themes and keyboard
└── main.py     # Start of the app and its shortcuts
```

### Code style

```bash
ruff check --fix src tests
ruff format src tests
```

### Build the executable

You need the development dependencies. The build works only for the system where you run it: Linux, macOS or Windows.

```bash
pyinstaller --noconfirm --clean --onedir --name hypnos --paths src --collect-data pykeepass --collect-submodules textual.widgets --collect-submodules rich._unicode_data --exclude-module tkinter --exclude-module textual_dev --exclude-module setuptools --optimize 1 --noupx src/main.py
```

Run it:

```bash
./dist/hypnos/hypnos
```

On Windows it is `dist\hypnos\hypnos.exe`. The executable needs the other files of the folder `dist/hypnos`: always move the whole folder.

| Option | Why |
| --- | --- |
| `--onedir` | Opens much faster than one single file (`--onefile`), which unpacks itself each time |
| `--collect-data`, `--collect-submodules` | Add the files that PyInstaller does not find alone |
| `--exclude-module` | Leaves out what the app does not use |
| `--optimize 1` | Removes the debug code of Python |
| `--noupx` | Does not compress the files on Windows, because it can break them |

### Tests

> **Status:** all the tests pass. If one fails, the last change broke something.

Tests verify that the app works and that your passwords are safe. If a change breaks something, a test fails.

#### Run the tests

```bash
# All the tests, several at the same time (faster)
pytest -n auto

# All the tests, one by one
pytest

# Only the tests with "vault" in the name
pytest -k vault

# Stop at the first error
pytest -x

# Show the name of each test
pytest -v
```

#### Types of tests

| Type | What does it test? | Example |
| --- | --- | --- |
| Unit | One small part | The recent vaults list has no duplicates |
| Integration | Our code with real `.kdbx` files | An entry is the same after saving |
| End-to-end | The complete app | Create, lock and unlock a vault |

#### Special techniques

| Technique | What do we do? | Example |
| --- | --- | --- |
| Adversarial | Try to break the app | Delete a vault when it is open |
| Property-based | Test one rule with many values, using [Hypothesis](https://hypothesis.readthedocs.io/) | The recent vaults list never has more than 4 vaults |
| Fuzzing | Open damaged `.kdbx` files | The app shows an error and does not close |

#### Rules

- Use only test vaults and test passwords, never real ones.
- If you find an error, write a test first. Then fix the code.
- Do not change a test only to make it pass.

## Thanks

Made with [Textual](https://textual.textualize.io/) and [pykeepass](https://github.com/libkeepass/pykeepass). Hypnos is not part of the KeePass or KeePassXC projects.

## License

[GPL-3.0](LICENSE). You can use, change and share Hypnos. If you share a changed version, you must also share its code with the same license.
