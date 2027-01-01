#!/bin/sh
# Installs or updates Hypnos on macOS and Linux. It does not need sudo.
#
#   curl -fsSL https://raw.githubusercontent.com/XanderL2/hypnos/main/install.sh | sh

set -eu

URL="https://github.com/XanderL2/hypnos/releases/latest/download"
APP_DIR="$HOME/.local/share/hypnos"
BIN_DIR="$HOME/.local/bin"

fail() {
    echo "Error: $1" >&2
    exit 1
}

# The name of the file for this computer
find_file() {
    case "$(uname -s)-$(uname -m)" in
        Darwin-arm64) echo "hypnos-macOS-ARM64.tar.gz" ;;
        Linux-x86_64) echo "hypnos-Linux-X64.tar.gz" ;;
        *) fail "there is no version of Hypnos for $(uname -s) $(uname -m)." ;;
    esac
}

sha256_of() {
    if command -v sha256sum >/dev/null; then
        sha256sum "$1" | cut -d " " -f 1
    else
        shasum -a 256 "$1" | cut -d " " -f 1
    fi
}

# Adds the folder to the file that the terminal reads when it opens
add_to_path() {
    line='export PATH="$HOME/.local/bin:$PATH"'

    case "$(basename "${SHELL:-}")-$(uname -s)" in
        zsh-*) config="${ZDOTDIR:-$HOME}/.zshrc" ;;
        bash-Darwin) config="$HOME/.bash_profile" ;;
        bash-*) config="$HOME/.bashrc" ;;
        *)
            echo "Done. Add $BIN_DIR to your PATH, and then run: hypnos"
            return
            ;;
    esac

    if ! grep -qsF "$line" "$config"; then
        printf '\n# Hypnos\n%s\n' "$line" >> "$config"
        echo "Added $BIN_DIR to your PATH, in $config."
    fi
    echo "Done. Open a new terminal and run: hypnos"
}

main() {
    file=$(find_file)
    temp=$(mktemp -d)
    trap 'rm -rf "$temp"' EXIT

    echo "Downloading Hypnos..."
    curl -fsSL "$URL/$file" -o "$temp/$file" || fail "the download failed."
    curl -fsSL "$URL/checksums.txt" -o "$temp/checksums.txt" || fail "the download failed."

    # Each line is: <sha256>  <name of the file>
    expected=$(grep " $file\$" "$temp/checksums.txt" | cut -d " " -f 1)
    if [ "$(sha256_of "$temp/$file")" != "$expected" ]; then
        fail "the download is damaged or someone changed it. Nothing was installed."
    fi

    tar -xzf "$temp/$file" -C "$temp"
    [ -x "$temp/hypnos/hypnos" ] || fail "the download is not complete. Nothing was installed."

    echo "Installing in $APP_DIR..."
    mkdir -p "$(dirname "$APP_DIR")" "$BIN_DIR"
    rm -rf "$APP_DIR"
    mv "$temp/hypnos" "$APP_DIR"
    ln -sf "$APP_DIR/hypnos" "$BIN_DIR/hypnos"

    case ":$PATH:" in
        *":$BIN_DIR:"*) echo "Done. Run: hypnos" ;;
        *) add_to_path ;;
    esac
}

# At the end: if the download of this script is cut, nothing runs
main
