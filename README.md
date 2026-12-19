# CampusSync

A lightweight, local-first academic calendar dashboard for students using Canvas LMS.

CampusSync turns an iCalendar (ICS) feed into a searchable list of academic events,
a calendar view, course filters, deadline summaries and personal completion tracking.
It runs with Python's standard library; no account, API key, or JavaScript build
step required.

## Quick start

Requires Python 3.11 or newer and a browser. From the repository directory:

```sh
python -m campussync.server
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000). Sample events appear
automatically, so you can explore the dashboard safely. Use Ctrl+C to stop the
server. If port 8000 is in use, add `--port 8080`.

On Windows, use `py` instead of `python` if needed. Some systems without
an IANA timezone database (notably Windows) may need `python -m pip install tzdata`.

## Connect Canvas

1. Open Canvas's Calendar page and locate its **Calendar Feed** link.
2. Copy the private ICS URL. Treat it like a password: anyone with the URL
   may be able to see your calendar.
3. In your terminal, set environment variables for the current shell.

macOS/Linux (Bash):

```sh
read -rs -p "Private Canvas feed URL: " CANVAS_ICS_URL; echo
export CANVAS_ICS_URL
export CAMPUS_TIMEZONE=America/Detroit
python -m campussync.server
```

Windows PowerShell:

```powershell
$env:CANVAS_ICS_URL = Read-Host "Private Canvas feed URL"
$env:CAMPUS_TIMEZONE = "America/Detroit"
py -m campussync.server
```

Use your own IANA timezone. The server fetches the feed on startup in the
browser and whenever you click **Refresh**. There are no automated sign-ins,
credential requests, or authentication bypasses. HTTPS feeds must be accessible
without a browser login; redirects are intentionally not followed.

Alternatively, download an ICS file from Canvas and click **Import ICS**.
Imports are processed in memory and disappear on reload unless reimported.

## Features and limits

- View upcoming, overdue and completed calendar events.
- Filter by course, date or search; navigate a monthly calendar.
- Mark events complete locally in your browser; this **does not** submit
  assignments or alter Canvas grades.
- Dates are shown in the browser timezone; all-day events retain their dates.
- Completion IDs persist locally; calendar contents are not persisted by the app.
- Canvas may include non-assignment events or omit items without calendar dates.
  Repeating entries are shown only at their initial occurrence; custom embedded
  timezones and complex calendar rules are not fully implemented.
- Intended for personal localhost use, not multi-user hosting.

## Development

```sh
python -m unittest discover -s tests -v
python -m compileall -q campussync
node --check campussync/static/app.js
```

The GitHub Actions workflow runs the tests on Python 3.11–3.13.

See [CONTRIBUTING.md](CONTRIBUTING.md), [ROADMAP.md](ROADMAP.md),
and [SECURITY.md](SECURITY.md) for development and privacy guidance.

CampusSync is an independent community project, not affiliated with Canvas
or any university. Licensed under the [MIT License](LICENSE).
