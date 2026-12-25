#!/bin/sh

# 1. POSIX-safe directory resolution (works in sh, dash, zsh, bash, etc.)
SCRIPT_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
SCRIPT="$SCRIPT_DIR/run.py"

if [ ! -f "$SCRIPT" ]; then
    echo "[ERROR] Could not find '$SCRIPT'" >&2
    exit 1
fi

# 2. Detect Python (prefer python3, fall back to python)
if command -v python3 >/dev/null 2>&1; then
    PY_CMD="python3"
elif command -v python >/dev/null 2>&1; then
    PY_CMD="python"
else
    echo "[ERROR] Neither python3 nor python was found in PATH." >&2
    exit 1
fi

# 3. Safely escape single quotes in the file path for nested sh -c execution
ESCAPED_SCRIPT=$(printf '%s' "$SCRIPT" | sed "s/'/'\\\\''/g")
USER_SHELL="${SHELL:-sh}"
CMD="$PY_CMD '$ESCAPED_SCRIPT' || { echo 'Exited with error. Press Enter to close...'; read _; }"

# 4. macOS (checks iTerm2 first, falls back to built-in Terminal.app)
case "$(uname -s)" in
    Darwin*)
        if [ -d "/Applications/iTerm.app" ]; then
            osascript -e "tell application \"iTerm\" to create window with default profile command \"$PY_CMD '$ESCAPED_SCRIPT'\""
        else
            osascript -e "tell application \"Terminal\" to do script \"$PY_CMD '$ESCAPED_SCRIPT'\""
        fi
        exit 0
        ;;
esac

# 5. Linux/BSD: Check user's $TERMINAL env var first
if [ -n "$TERMINAL" ] && command -v "$TERMINAL" >/dev/null 2>&1; then
    "$TERMINAL" -e sh -c "$CMD" &
    exit 0
fi

# 6. Linux/BSD: Cascade through common desktop terminal emulators
for term in x-terminal-emulator gnome-terminal konsole xfce4-terminal kitty alacritty mate-terminal lxterminal terminator tilix xterm; do
    if command -v "$term" >/dev/null 2>&1; then
        case "$term" in
            gnome-terminal|tilix)
                "$term" -- sh -c "$CMD" &
                ;;
            *)
                "$term" -e sh -c "$CMD" &
                ;;
        esac
        exit 0
    fi
done

# 7. Headless fallback: Log cleanly to XDG state directory
LOG_DIR="${XDG_STATE_HOME:-$HOME/.local/state}"
mkdir -p "$LOG_DIR"
echo "[WARN] No GUI terminal found. Running headless; logging to $LOG_DIR/fallback.log" >&2
"$PY_CMD" "$SCRIPT" > "$LOG_DIR/bootstrapper.log" 2>&1 &
