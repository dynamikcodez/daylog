#!/usr/bin/env bash
# ─────────────────────────────────────────────────────────────
# DayLog Installer
# ─────────────────────────────────────────────────────────────

DAYLOG_DIR="$HOME/daylog"
SCRIPTS_DIR="$DAYLOG_DIR/scripts"
SCREENSHOTS_DIR="$DAYLOG_DIR/screenshots"

echo ""
echo "═══════════════════════════════════════════"
echo "        DayLog — Setup"
echo "═══════════════════════════════════════════"
echo ""

# ── 1. Directories ────────────────────────────────────────────
mkdir -p "$SCREENSHOTS_DIR"
echo "✓ Directories ready"

# ── 2. Screenshot tool ────────────────────────────────────────
echo ""
echo "Checking screenshot tools..."

TOOL=""
for t in scrot gnome-screenshot maim grim; do
    if command -v "$t" &>/dev/null; then
        TOOL="$t"
        echo "✓ Found: $t"
        break
    fi
done

if [ -z "$TOOL" ]; then
    echo "→ None found. Installing scrot..."
    sudo apt-get update -qq && sudo apt-get install -y scrot
    TOOL="scrot"
    echo "✓ Installed scrot"
fi

# ── 3. Make scripts executable ────────────────────────────────
chmod +x "$SCRIPTS_DIR"/*.sh "$SCRIPTS_DIR"/*.py 2>/dev/null
echo "✓ Scripts executable"

# ── 4. Detect display ─────────────────────────────────────────
echo ""
echo "Detecting display environment..."

# Prefer the current session's values
DETECTED_DISPLAY="${DISPLAY:-}"
DETECTED_XAUTH="${XAUTHORITY:-$HOME/.Xauthority}"

# If DISPLAY isn't set (running as root or headless), scan /proc
if [ -z "$DETECTED_DISPLAY" ]; then
    for pid in /proc/[0-9]*/environ; do
        [ -r "$pid" ] || continue
        env=$(tr '\0' '\n' < "$pid" 2>/dev/null)
        d=$(echo "$env" | grep '^DISPLAY=' | head -1 | cut -d= -f2-)
        if [[ "$d" == :* ]]; then
            DETECTED_DISPLAY="$d"
            xa=$(echo "$env" | grep '^XAUTHORITY=' | head -1 | cut -d= -f2-)
            [ -f "$xa" ] && DETECTED_XAUTH="$xa"
            break
        fi
    done
fi

DETECTED_DISPLAY="${DETECTED_DISPLAY:-:0}"

echo "  DISPLAY:    $DETECTED_DISPLAY"
echo "  XAUTHORITY: $DETECTED_XAUTH"
echo "  Session:    ${XDG_SESSION_TYPE:-unknown}"

# ── 5. Write fix_display.sh with detected values ──────────────
cat > "$SCRIPTS_DIR/fix_display.sh" << FIXEOF
#!/usr/bin/env bash
# Re-syncs the cron job display vars from your current session.
# Run this after reboot if screenshots stop working.

SCRIPTS_DIR="\$HOME/daylog/scripts"
CURRENT_DISPLAY="\${DISPLAY:-:0}"
CURRENT_XAUTH="\${XAUTHORITY:-\$HOME/.Xauthority}"

CRON_JOB="*/10 * * * * DISPLAY=\$CURRENT_DISPLAY XAUTHORITY=\$CURRENT_XAUTH \$SCRIPTS_DIR/screenshot_daemon.sh"

(crontab -l 2>/dev/null | grep -v screenshot_daemon; echo "\$CRON_JOB") | crontab -
echo "✓ Cron updated: DISPLAY=\$CURRENT_DISPLAY XAUTHORITY=\$CURRENT_XAUTH"
crontab -l | grep screenshot
FIXEOF
chmod +x "$SCRIPTS_DIR/fix_display.sh"

# ── 6. Write status.sh ────────────────────────────────────────
cat > "$SCRIPTS_DIR/status.sh" << 'STATUSEOF'
#!/usr/bin/env bash
# DayLog status — run anytime to check everything is working

DAYLOG_DIR="$HOME/daylog"
SCREENSHOTS_DIR="$DAYLOG_DIR/screenshots"
TODAY=$(date +%Y-%m-%d)

echo ""
echo "═══════════════════════════════════════"
echo "  DayLog Status"
echo "═══════════════════════════════════════"
echo ""

# Cron
echo "── Cron job ──────────────────────────"
CRON=$(crontab -l 2>/dev/null | grep screenshot_daemon || echo "NOT FOUND")
echo "  $CRON"
echo ""

# Display env
echo "── Display environment ───────────────"
echo "  DISPLAY:     ${DISPLAY:-not set}"
echo "  XAUTHORITY:  ${XAUTHORITY:-not set}"
echo "  Session:     ${XDG_SESSION_TYPE:-unknown}"
echo ""

# Last log entries
echo "── Last 5 log entries ────────────────"
if [ -f "$DAYLOG_DIR/daylog.log" ]; then
    tail -5 "$DAYLOG_DIR/daylog.log"
else
    echo "  No log yet."
fi
echo ""

# Today's screenshots
echo "── Today's screenshots ($TODAY) ──────"
TODAY_DIR="$SCREENSHOTS_DIR/$TODAY"
if [ -d "$TODAY_DIR" ]; then
    COUNT=$(ls "$TODAY_DIR"/*.png 2>/dev/null | wc -l)
    LATEST=$(ls -t "$TODAY_DIR"/*.png 2>/dev/null | head -1)
    echo "  Count:  $COUNT"
    echo "  Latest: $(basename "$LATEST" 2>/dev/null || echo none)"
    if [ -f "$LATEST" ]; then
        SIZE=$(du -h "$LATEST" | cut -f1)
        echo "  Size:   $SIZE"
        # Warn if suspiciously small
        BYTES=$(stat -c '%s' "$LATEST" 2>/dev/null || echo 0)
        if [ "$BYTES" -lt 5120 ]; then
            echo "  ⚠ WARNING: Latest screenshot looks blank (${BYTES} bytes)"
            echo "    → Run: bash ~/daylog/scripts/fix_display.sh"
        else
            echo "  ✓ Screenshot looks good"
        fi
    fi
else
    echo "  No screenshots yet today."
fi
echo ""

# Next capture
echo "── Next capture ──────────────────────"
MINUTE=$(date +%M | sed 's/^0//')
NEXT=$(( (MINUTE / 10 + 1) * 10 ))
[ "$NEXT" -ge 60 ] && NEXT="next hour"
echo "  Around minute :${NEXT} of this hour"
echo ""
STATUSEOF
chmod +x "$SCRIPTS_DIR/status.sh"
echo "✓ status.sh created"

# ── 7. Install cron job with proper env ───────────────────────
echo ""
echo "Setting up cron job..."

CRON_JOB="*/10 * * * * DISPLAY=$DETECTED_DISPLAY XAUTHORITY=$DETECTED_XAUTH $SCRIPTS_DIR/screenshot_daemon.sh"

(crontab -l 2>/dev/null | grep -v screenshot_daemon; echo "$CRON_JOB") | crontab -
echo "✓ Cron job set"
echo "  $CRON_JOB"

# ── 8. Test capture ───────────────────────────────────────────
echo ""
echo "Running test capture..."
bash "$SCRIPTS_DIR/screenshot_daemon.sh"

# Check result
sleep 1
LATEST=$(ls -t "$SCREENSHOTS_DIR/$( date +%Y-%m-%d)"/*.png 2>/dev/null | head -1)
if [ -f "$LATEST" ]; then
    BYTES=$(stat -c '%s' "$LATEST")
    if [ "$BYTES" -gt 5120 ]; then
        echo "✓ Test screenshot looks good ($(du -h "$LATEST" | cut -f1))"
    else
        echo "⚠ Screenshot taken but may be blank (${BYTES} bytes)"
        echo "  → Run: bash $SCRIPTS_DIR/fix_display.sh"
        echo "  → Then: bash $SCRIPTS_DIR/screenshot_daemon.sh"
    fi
else
    echo "⚠ No screenshot found. Check log:"
    tail -3 "$DAYLOG_DIR/daylog.log" 2>/dev/null
fi

# ── 9. Summary ────────────────────────────────────────────────
echo ""
echo "═══════════════════════════════════════════"
echo "  ✓ DayLog installed"
echo "═══════════════════════════════════════════"
echo ""
echo "  Screenshots  →  $SCREENSHOTS_DIR"
echo "  Log          →  $DAYLOG_DIR/daylog.log"
echo ""
echo "  Commands:"
echo "  bash ~/daylog/scripts/status.sh          ← check everything"
echo "  bash ~/daylog/scripts/fix_display.sh     ← fix after reboot"
echo "  python3 ~/daylog/scripts/viewer.py       ← browse sessions"
echo "  python3 ~/daylog/scripts/summarize_day.py ← content brief"
echo ""
echo "  To add API key for AI summaries:"
echo "  echo 'export ANTHROPIC_API_KEY=sk-ant-...' >> ~/.bashrc && source ~/.bashrc"
echo ""
