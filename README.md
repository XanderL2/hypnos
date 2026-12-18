# Password Manager

## Configuración

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## For dev:

```bash
# Normal mode
python main.py

# Run in Dev mode
textual run --dev src/main.py

# Textual console:
textual console

# Textual console (Only prints and Logs)
textual console -x EVENT -x DEBUG -x SYSTEM
```
