#!/usr/bin/env bash
# ─────────────────────────────────────────────────────────────
# DayLog Screenshot Daemon
# Triggered by cron every 10 minutes.
# ─────────────────────────────────────────────────────────────

SCREENSHOT_DIR="$HOME/daylog/screenshots"
LOG_FILE="$HOME/daylog/daylog.log"

TODAY=$(date +%Y-%m-%d)
TIME=$(date +%H-%M-%S)
DAILY_DIR="$SCREENSHOT_DIR/$TODAY"
mkdir -p "$DAILY_DIR"
FILENAME="$DAILY_DIR/${TODAY}_${TIME}.png"

log() { echo "[$(date '+%Y-%m-%d %H:%M:%S')] $1" >> "$LOG_FILE"; }

# ── Resolve DISPLAY + XAUTHORITY from the live session ───────
# Cron has no display context. We find the active X session by
# looking at running processes, then pull the correct auth cookie.

resolve_display() {
    # 1. Use env vars if already set (manual run / systemd)
    if [ -n "$DISPLAY" ] && [ -n "$XAUTHORITY" ]; then
        return 0
    fi

    # 2. Find DISPLAY from a running process that has one
    local found_display found_xauth found_uid

    # Look through all processes for DISPLAY env var
    for pid in /proc/[0-9]*/environ; do
        [ -r "$pid" ] || continue
        local env
        env=$(tr '\0' '\n' < "$pid" 2>/dev/null)
        local d
        d=$(echo "$env" | grep '^DISPLAY=' | head -1 | cut -d= -f2-)
        if [[ "$d" == :* ]]; then
            found_display="$d"
            found_xauth=$(echo "$env" | grep '^XAUTHORITY=' | head -1 | cut -d= -f2-)
            found_uid=$(stat -c '%u' "$pid" 2>/dev/null)
            break
        fi
    done

    if [ -n "$found_display" ]; then
        export DISPLAY="$found_display"
        if [ -n "$found_xauth" ] && [ -f "$found_xauth" ]; then
            export XAUTHORITY="$found_xauth"
        else
            # Fall back to ~/.Xauthority of the owning user
            local uname
            uname=$(id -nu "$found_uid" 2>/dev/null || echo "$USER")
            local home
            home=$(eval echo "~$uname")
            export XAUTHORITY="$home/.Xauthority"
        fi
        return 0
    fi

    # 3. Fallback defaults
    export DISPLAY=":0"
    export XAUTHORITY="$HOME/.Xauthority"
    log "WARN: Could not detect live display — using fallback DISPLAY=:0"
}

# ── Capture ───────────────────────────────────────────────────
capture_screenshot() {
    resolve_display
    log "DEBUG: DISPLAY=$DISPLAY XAUTHORITY=$XAUTHORITY"

    # scrot (X11, most reliable on Ubuntu)
    if command -v scrot &>/dev/null; then
        scrot "$FILENAME" 2>>"$LOG_FILE" && return 0
    fi

    # gnome-screenshot (GNOME/X11 and some Wayland setups)
    if command -v gnome-screenshot &>/dev/null; then
        gnome-screenshot -f "$FILENAME" 2>>"$LOG_FILE" && return 0
    fi

    # maim (X11)
    if command -v maim &>/dev/null; then
        maim "$FILENAME" 2>>"$LOG_FILE" && return 0
    fi

    # grim (pure Wayland / Sway)
    if command -v grim &>/dev/null; then
        grim "$FILENAME" 2>>"$LOG_FILE" && return 0
    fi

    # ImageMagick import (X11 fallback)
    if command -v import &>/dev/null; then
        import -window root "$FILENAME" 2>>"$LOG_FILE" && return 0
    fi

    return 1
}

# ── Validate the file isn't blank / zero-size ─────────────────
validate_screenshot() {
    [ -f "$FILENAME" ] || return 1
    local size
    size=$(stat -c '%s' "$FILENAME" 2>/dev/null || echo 0)
    # Anything under 5KB on a real screen is almost certainly blank
    [ "$size" -gt 5120 ] && return 0
    log "WARN: Screenshot exists but looks blank (${size} bytes) — $FILENAME"
    return 1
}

# ── Main ──────────────────────────────────────────────────────
if capture_screenshot && validate_screenshot; then
    SIZE=$(du -h "$FILENAME" | cut -f1)
    log "CAPTURED: $FILENAME ($SIZE)"
else
    log "FAILED: No screenshot taken. DISPLAY=$DISPLAY — run: bash ~/daylog/scripts/status.sh"
fi
