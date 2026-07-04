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
