<div align="center">

# 🌙 Hypnos

### Your passwords, in your terminal

A password manager inspired by **Vim** and compatible with **KeePass**.<br>
No account, no server, no cloud.

[![Release](https://img.shields.io/github/v/release/XanderL2/hypnos?style=flat-square&label=release&color=b8a6ff&labelColor=151922)](https://github.com/XanderL2/hypnos/releases/latest)
[![CI](https://img.shields.io/github/actions/workflow/status/XanderL2/hypnos/ci.yaml?branch=main&style=flat-square&label=tests&labelColor=151922)](https://github.com/XanderL2/hypnos/actions/workflows/ci.yaml)
![Linux, macOS and Windows](https://img.shields.io/badge/system-Linux%20%7C%20macOS%20%7C%20Windows-7cc4ff?style=flat-square&labelColor=151922)
[![License: GPL-3.0](https://img.shields.io/badge/license-GPL--3.0-7ee0c3?style=flat-square&labelColor=151922)](LICENSE)

[**Install**](#installation) · [**First steps**](#first-steps) · [**Shortcuts**](#shortcuts) · [**Security**](#security) · [**Development**](#development)

<img src="docs/images/unlock.png" alt="The unlock screen of Hypnos, with the Dracula theme" width="850">

</div>

---

Hypnos keeps your passwords in an encrypted `.kdbx` file on your computer. It is the same format as KeePass, so you can open your vault with KeePassXC and other apps too.

## Features

<table>
  <tr>
    <td width="50%" valign="top"><b>🔐 KeePass vaults</b><br>Create and open <code>.kdbx</code> files, with AES-256 or ChaCha20.</td>
    <td width="50%" valign="top"><b>⌨️ Inspired by Vim</b><br>Move with <code>j</code> and <code>k</code>, delete with <code>dd</code>, save with <code>:w</code>. The mouse works too.</td>
  </tr>
  <tr>
    <td width="50%" valign="top"><b>🗂️ Groups and entries</b><br>With username, password, URL, notes and expiry date.</td>
    <td width="50%" valign="top"><b>🎲 Password generator</b><br>Strong random passwords with one shortcut.</td>
  </tr>
  <tr>
    <td width="50%" valign="top"><b>🔎 Search</b><br>Find any entry of the vault.</td>
    <td width="50%" valign="top"><b>♻️ Recycle bin</b><br>Restore what you deleted by mistake.</td>
  </tr>
  <tr>
    <td width="50%" valign="top"><b>⏱️ Automatic lock</b><br>The vault locks itself after 5 minutes without keys or mouse.</td>
    <td width="50%" valign="top"><b>🎨 Themes</b><br>Hush, Nord, Dracula and Hush Light.</td>
  </tr>
</table>

## Screenshots

<div align="center">

**All your entries, with the details on the right**

<img src="docs/images/browser.png" alt="A vault open in Hypnos, with its groups, its entries and the details of one entry. Nord theme" width="850">

<br>

**Edit an entry and see how strong its password is**

<img src="docs/images/entry.png" alt="The window to edit an entry, with the strength of its password. Dracula theme" width="850">

</div>

## Installation

You don't need Python or administrator permissions. Hypnos works on macOS (Apple Silicon), Linux (x64) and Windows (x64).

The same command **installs and updates** Hypnos.

### macOS and Linux

Run this in your terminal:

```bash
curl -fsSL https://raw.githubusercontent.com/XanderL2/hypnos/main/install.sh | sh
```

### Windows

Run this in **PowerShell**. It does not work in the Command Prompt (`cmd`):

```powershell
irm https://raw.githubusercontent.com/XanderL2/hypnos/main/install.ps1 | iex
```

### Open Hypnos

Open a **new** terminal and run:

```bash
hypnos
```

> [!NOTE]
> The first time can be slow on macOS, because the system checks the app.

The installer checks the SHA-256 of the download. You can also download the files from the [releases page](https://github.com/XanderL2/hypnos/releases).

### Update

Close Hypnos and run the [install command](#installation) of your system again. It replaces the app with the latest version. Your vaults and settings stay the same.

## Uninstall

Close Hypnos first.

> [!NOTE]
> These commands **do not delete your vaults**: your `.kdbx` files stay where you saved them.

### macOS and Linux

```bash
rm -r ~/.local/share/hypnos
rm ~/.local/bin/hypnos
```

The installer may have added two lines to `~/.zshrc`, `~/.bashrc` or `~/.bash_profile`: `# Hypnos` and the `PATH` line below it. You can delete them if no other program uses `~/.local/bin`.

### Windows

Run this in **PowerShell**:

```powershell
Remove-Item "$env:LOCALAPPDATA\Programs\hypnos" -Recurse
```

The folder stays in your user `Path`. It does nothing, but you can remove it in "Edit environment variables for your account".

<details>
<summary><b>Delete the settings too</b> (optional)</summary>

Hypnos keeps its settings and the list of recent vaults in another folder:

| System | Command |
| --- | --- |
| macOS | `rm -r ~/Library/Application\ Support/password_manager` |
| Linux | `rm -r ~/.local/share/password_manager` |
| Windows (PowerShell) | `Remove-Item "$env:LOCALAPPDATA\password_manager" -Recurse` |

</details>

## First steps

1. Open Hypnos and create a vault, or write the path of one that you already have.
2. Press <kbd>O</kbd> to create a group and <kbd>o</kbd> to create an entry.
3. Press <kbd>y</kbd> to copy the password of the selected entry.
4. Press <kbd>?</kbd> to see all the shortcuts.

## Shortcuts

There are two modes, like in Vim, and the bar at the bottom shows the current one:

- **NORMAL:** the keys are shortcuts.
- **INSIDE:** you write in a text box. Press <kbd>esc</kbd> to go back to NORMAL.

| Move | |
| --- | --- |
| <kbd>j</kbd> <kbd>k</kbd> | Down / up |
| <kbd>enter</kbd> <kbd>esc</kbd> | Go inside / leave |
| <kbd>gg</kbd> <kbd>G</kbd> | Top / bottom |
| <kbd>/</kbd> | Search |

| Entries and groups | |
| --- | --- |
| <kbd>o</kbd> <kbd>O</kbd> | New entry / new group |
| <kbd>i</kbd> | Edit the entry |
| <kbd>r</kbd> | Rename the group |
| <kbd>y</kbd> <kbd>Y</kbd> | Copy the password / the username |
| <kbd>v</kbd> <kbd>V</kbd> | Show or hide the notes / the password |
| <kbd>dd</kbd> | Delete |
| <kbd>0</kbd> | Open the recycle bin |
| <kbd>ctrl</kbd>+<kbd>g</kbd> | New random password, in the entry window |

| App | |
| --- | --- |
| <kbd>ctrl</kbd>+<kbd>l</kbd> | Lock the vault |
| <kbd>:set</kbd> | Settings |
| <kbd>?</kbd> | Help |
| <kbd>q</kbd> <kbd>:q!</kbd> | Close / quit |

## Security

- The vault **locks itself after 5 minutes** without keys or mouse.
- Copied passwords and usernames **leave the clipboard after 20 seconds**.
- If another program changed the vault, Hypnos **does not overwrite it**.
- Passwords and notes are hidden until you ask to see them.
- Your master password is never saved.

> [!WARNING]
> If you forget your master password, **nobody can open your vault**.

Hypnos can't protect you if there is a virus on your computer. It does not support key files yet.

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

<details>
<summary><b>Build the executable</b></summary>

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

</details>

<details>
<summary><b>Tests</b></summary>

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

</details>

## Thanks

Made with [Textual](https://textual.textualize.io/) and [pykeepass](https://github.com/libkeepass/pykeepass). Hypnos is not part of the KeePass or KeePassXC projects.

## License

[GPL-3.0](LICENSE). You can use, change and share Hypnos. If you share a changed version, you must also share its code with the same license.
