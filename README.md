# Hypnos

A password manager for the terminal. It is an alternative to KeePass and uses the same `.kdbx` files.

Made with [Textual](https://textual.textualize.io/) and [pykeepass](https://github.com/libkeepass/pykeepass).

> **Important:** this project is in development. Always keep another copy of your passwords.

## Installation

```bash
python3 -m venv .venv
source .venv/bin/activate

# To use the app
pip install -r requirements.txt

# To develop the app
pip install -r requirements-dev.txt
```

## Run the app

```bash
# Normal mode
python src/main.py

# Development mode
textual run --dev src/main.py

# Textual console (use a second terminal)
textual console

# Textual console (only prints and logs)
textual console -x EVENT -x DEBUG -x SYSTEM
```

## Build the executable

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

## Tests

> **Status:** all the tests pass. If one fails, the last change broke something.

Tests verify that the app works and that your passwords are safe. If a change breaks something, a test fails.

### Run the tests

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

### Types of tests

| Type | What does it test? | Example |
| --- | --- | --- |
| Unit | One small part | The recent vaults list has no duplicates |
| Integration | Our code with real `.kdbx` files | An entry is the same after saving |
| End-to-end | The complete app | Create, lock and unlock a vault |

### Special techniques

| Technique | What do we do? | Example |
| --- | --- | --- |
| Adversarial | Try to break the app | Delete a vault when it is open |
| Property-based | Test one rule with many values, using [Hypothesis](https://hypothesis.readthedocs.io/) | The recent vaults list never has more than 4 vaults |
| Fuzzing | Open damaged `.kdbx` files | The app shows an error and does not close |

### Rules

- Use only test vaults and test passwords, never real ones.
- If you find an error, write a test first. Then fix the code.
- Do not change a test only to make it pass.
