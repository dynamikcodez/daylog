#!/usr/bin/env bash
# Re-syncs the cron job display vars from your current session.
# Run this after reboot if screenshots stop working.

SCRIPTS_DIR="$HOME/daylog/scripts"
CURRENT_DISPLAY="${DISPLAY:-:0}"
CURRENT_XAUTH="${XAUTHORITY:-$HOME/.Xauthority}"

CRON_JOB="*/10 * * * * DISPLAY=$CURRENT_DISPLAY XAUTHORITY=$CURRENT_XAUTH $SCRIPTS_DIR/screenshot_daemon.sh"

(crontab -l 2>/dev/null | grep -v screenshot_daemon; echo "$CRON_JOB") | crontab -
echo "✓ Cron updated: DISPLAY=$CURRENT_DISPLAY XAUTHORITY=$CURRENT_XAUTH"
crontab -l | grep screenshot
