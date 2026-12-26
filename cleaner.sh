#!/bin/bash

cd "$(dirname "${BASH_SOURCE[0]}")" || exit 1

MODE="prompt"

show_help() {
    echo "Usage: $(basename "$0") [OPTION]"
    echo ""
    echo "Cleans __pycache__ folders inside src/, with an option to remove logs/."
    echo ""
    echo "Options:"
    echo "  -a,  --all           Clear both caches and logs without prompting"
    echo "  -co, --caches-only   Clear caches only without prompting for logs"
    echo "  -lo, --logs-only     Clear logs only, skipping cache cleanup"
    echo "  -h,  --help          Display this help message and exit"
}

pause_exit() {
    local code=$1
    read -n 1 -s -r -p "Press any key to continue . . ."
    echo ""
    exit "$code"
}

if [ $# -gt 0 ]; then
    case "$1" in
        -h|--help)
            show_help
            exit 0
            ;;
        -a|--all)
            MODE="all"
            ;;
        -co|--caches-only)
            MODE="caches"
            ;;
        -lo|--logs-only)
            MODE="logs"
            ;;
        *)
            echo "Unknown option: $1"
            echo "Use -h or --help for usage information."
            pause_exit 1
            ;;
    esac
fi

CACHE_ERR=0
LOG_ERR=0

# --- Cache Cleanup ---
if [ "$MODE" != "logs" ]; then
    echo "Cleaning caches inside 'src/' and 'config/'..."

    TARGETS=()
    [ -d "src" ] && TARGETS+=("src")
    [ -d "config" ] && TARGETS+=("config")

    if [ ${#TARGETS[@]} -gt 0 ]; then
        find "${TARGETS[@]}" -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null

        REMAINING=$(find "${TARGETS[@]}" -type d -name "__pycache__" 2>/dev/null)

        if [ -n "$REMAINING" ]; then
            echo "Standard deletion failed partially, attempting fallback ..."

            python3 -c "
            import pathlib, shutil
            for target in ('src', 'config'):
                base = pathlib.Path(target)
                if base.is_dir():
                    for p in base.rglob('__pycache__'):
                        if p.is_dir():
                            try:
                                shutil.rmtree(p, ignore_errors=True)
                                print(f'Fallback removed: {p}')
                            except Exception as e:
                                print(f'Fallback failed to remove {p}: {e}')
            "
        fi

        FINAL=$(find "${TARGETS[@]}" -type d -name "__pycache__" 2>/dev/null)

        if [ -n "$FINAL" ]; then
            echo "[ERROR] Could not delete SOME cache folders. Please check and ensure no processes are utilizing cache."
            CACHE_ERR=1
        else
            echo "Cache was deleted successfully."
        fi
    else
        echo "Cache was deleted successfully."
    fi
    echo ""
fi

# --- Prompt or Route to Logs ---
if [ "$MODE" = "caches" ]; then
    pause_exit "$CACHE_ERR"
fi

if [ "$MODE" = "prompt" ]; then
    while true; do
        read -r -p "Do you want to clear logs too? (y/N): " REPLY
        case "$REPLY" in
            [Yy])
                echo ""
                break
                ;;
            [Nn])
                echo ""
                pause_exit "$CACHE_ERR"
                ;;
        esac
    done
fi

# --- Logs Cleanup ---
LOG_DIR="logs"
if [ -d "$LOG_DIR" ]; then
    echo "Removing: \"$LOG_DIR\""
    rm -rf "$LOG_DIR" 2>/dev/null

    if [ -d "$LOG_DIR" ]; then
        echo "Standard deletion failed partially for \"$LOG_DIR\", attempting fallback ..."

        python3 -c "
        import shutil
        try:
            shutil.rmtree('$LOG_DIR', ignore_errors=True)
        except Exception as e:
            print(f'Fallback failed to remove $LOG_DIR: {e}')
        "
        if [ -d "$LOG_DIR" ]; then
            echo "[ERROR] Could not delete \"$LOG_DIR\". Please check for any processes utilizing logs."
            LOG_ERR=1
        else
            echo "Fallback successfully removed \"$LOG_DIR\"."
            echo "Logs were deleted successfully."
        fi
    else
        echo "Logs were deleted successfully."
    fi
else
    echo "No \"$LOG_DIR\" folder found."
fi

if [ "$CACHE_ERR" -eq 1 ] || [ "$LOG_ERR" -eq 1 ]; then
    pause_exit 1
fi

pause_exit 0
