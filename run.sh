#!/usr/bin/env bash

SCRIPT="./run.py"
CMD="python3 '$SCRIPT'; exec bash"

# 1. Check macOS first
if [[ "$OSTYPE" == "darwin"* ]]; then
    osascript -e "tell application \"Terminal\" to do script \"python3 '$SCRIPT'\""
    exit 0
fi

# 2. Check the user's $TERMINAL environment variable (common on Arch/Wayland/custom setups)
if [[ -n "$TERMINAL" ]] && command -v "$TERMINAL" >/dev/null 2>&1; then
    "$TERMINAL" -e bash -c "$CMD" &
    exit 0
fi

# 3. Cascade through common Linux terminal emulators
for term in x-terminal-emulator gnome-terminal konsole xfce4-terminal kitty alacritty mate-terminal lxterminal terminator tilix xterm; do
    if command -v "$term" >/dev/null 2>&1; then
        case "$term" in
            gnome-terminal|tilix)
                "$term" -- bash -c "$CMD" &
                ;;
            *)
                "$term" -e bash -c "$CMD" &
                ;;
        esac
        exit 0
    fi
done

# 4. Fallback if no GUI terminal is found (log to file so it doesn't fail silently)
echo "No GUI terminal found. Running headless." >&2
python3 "$SCRIPT" > ./fallback.log 2>&1 &
