# DayLog

Automatic screenshot capture every 10 minutes. Terminal browser to annotate 
your sessions. AI-powered content briefs from your actual work history.

Built for builders who want to document what they're making without thinking about it.

---

## Install

```bash
git clone https://github.com/yourname/daylog.git ~/daylog
bash ~/daylog/scripts/install.sh
```

The installer:
- Detects your display server (X11 / Wayland / GNOME)
- Installs `scrot` if no screenshot tool is found
- Reads your live `$DISPLAY` and `$XAUTHORITY` and bakes them into cron
- Takes a test screenshot and validates it isn't blank
- Creates `status.sh` so you can verify it's working anytime

---

## Verify it's working

```bash
bash ~/daylog/scripts/status.sh
```

Shows: cron job, display vars, last 5 log entries, today's screenshot count, 
latest file size (warns if blank).

---

## Usage

**Browse sessions**
```bash
python3 ~/daylog/scripts/viewer.py
```

- `[number]` — open a day or screenshot
- `n 3 your note` — annotate screenshot #3
- `l` — set a label for the whole day
- `e` — export day as markdown
- `b` — back, `q` — quit

**Generate a content brief**
```bash
python3 ~/daylog/scripts/summarize_day.py          # today
python3 ~/daylog/scripts/summarize_day.py --week   # last 7 days
python3 ~/daylog/scripts/summarize_day.py --save   # write to file
```

With `ANTHROPIC_API_KEY` set, Claude reads your session data and outputs:
what you built, your peak focus window, 3–5 content angles, tomorrow's momentum item.

**Add your API key**
```bash
echo 'export ANTHROPIC_API_KEY=sk-ant-your-key' >> ~/.bashrc
source ~/.bashrc
```

---

## After reboot

If screenshots stop working (Ubuntu resets display auth on login):

```bash
bash ~/daylog/scripts/fix_display.sh
```

Re-reads your current `$DISPLAY` and `$XAUTHORITY` and updates the cron job.

---

## Manual screenshot

```bash
bash ~/daylog/scripts/screenshot_daemon.sh
```

Then check `~/daylog/daylog.log` for CAPTURED / FAILED / WARN lines.

---

## Adjust interval

Default: every 10 minutes.

```bash
crontab -e
# Change */10 to */5, */15, */30, etc.
```

---

## File structure

```
~/daylog/
├── screenshots/
│   └── YYYY-MM-DD/
│       └── YYYY-MM-DD_HH-MM-SS.png
├── notes.json          ← your annotations
├── daylog.log          ← capture log (CAPTURED / FAILED / WARN)
└── scripts/
    ├── install.sh
    ├── screenshot_daemon.sh
    ├── fix_display.sh
    ├── status.sh
    ├── viewer.py
    └── summarize_day.py
```

---

## Troubleshooting

**Blank screenshots** — the most common issue. Means cron ran but couldn't reach your display.
```bash
bash ~/daylog/scripts/fix_display.sh
bash ~/daylog/scripts/screenshot_daemon.sh
bash ~/daylog/scripts/status.sh   # check if size > 5KB
```

**No screenshots at all**
```bash
cat ~/daylog/daylog.log           # see exact error
crontab -l | grep screenshot      # confirm cron job exists
```

**After reboot**
```bash
bash ~/daylog/scripts/fix_display.sh
```

---

## Privacy

Everything stays local. Nothing is uploaded unless you run `summarize_day.py` with an API key.

Pause captures:
```bash
crontab -l | grep -v screenshot_daemon | crontab -
```

Resume:
```bash
bash ~/daylog/scripts/fix_display.sh
```

---

## Requirements

- Ubuntu 20.04+
- Python 3.10+
- One of: `scrot`, `gnome-screenshot`, `maim`, or `grim` (installer handles this)
- Optional: `ANTHROPIC_API_KEY` for AI summaries

## License

MIT
