"""Read the non-recurring VEVENT entries used in Canvas calendar feeds."""
import hashlib
import re
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


def unescape(value):
    return re.sub(r"\\([nN,;\\])", lambda m: "\n" if m[1].lower() == "n" else m[1], value)


def date_value(value, params, default_zone):
    if re.fullmatch(r"\d{8}", value):
        return datetime.strptime(value, "%Y%m%d").date().isoformat(), True
    if not re.fullmatch(r"\d{8}T(?:\d{4}|\d{6})Z?", value):
        raise ValueError("Invalid iCalendar date-time format.")
    utc = value.endswith("Z")
    raw = value.removesuffix("Z")
    pattern = "%Y%m%dT%H%M%S" if len(raw) == 15 else "%Y%m%dT%H%M"
    parsed = datetime.strptime(raw, pattern)
    zone = timezone.utc if utc else ZoneInfo(params.get("TZID", default_zone))
    return parsed.replace(tzinfo=zone).isoformat(), False


def parse_calendar(source, default_zone="UTC"):
    """Return events and warnings; malformed dates are skipped, not invented."""
    if not re.search(r"(?im)^BEGIN:VCALENDAR\s*$", source):
        raise ValueError("This doesn't look like an ICS calendar.")
    ZoneInfo(default_zone)
    lines = re.sub(r"\r?\n[ \t]", "", source).splitlines()
    events, warnings = {}, []
    current = None
    depth = 0
    for line in lines:
        if line.upper() == "BEGIN:VEVENT":
            current, depth = {}, 0
        elif current is None:
            continue
        elif line.upper() == "END:VEVENT":
            item = current
            current = None
            if item.get("STATUS", ({}, ""))[1].upper() == "CANCELLED":
                continue
            if "DTSTART" not in item:
                warnings.append("Skipped an event without a start date.")
                continue
            try:
                params, value = item["DTSTART"]
                start, all_day = date_value(value, params, default_zone)
            except (ValueError, ZoneInfoNotFoundError):
                warnings.append("Skipped an event with an unsupported date or time zone.")
                continue
            if "RRULE" in item or "RDATE" in item:
                warnings.append("A repeating event is shown only at its original start.")
            def get(key, fallback=""):
                return unescape(item.get(key, ({}, fallback))[1])
            title = get("SUMMARY", "Untitled event")
            # Canvas commonly includes the course name in square brackets.
            match = re.search(r"\s*\[([^\[\]]+)\]\s*$", title)
            course = match.group(1) if match else get("CATEGORIES", "Other").split(",")[0]
            title = title[:match.start()].strip() if match else title
            uid = get("UID", title + start) + get("RECURRENCE-ID")
            event_id = hashlib.sha256(uid.encode()).hexdigest()[:24]
            url = get("URL")
            if not url.startswith("https://"):
                url = ""
            events[event_id] = dict(id=event_id, title=title or "Untitled event", course=course or "Other",
                                    start=start, allDay=all_day, url=url)
        elif line.upper().startswith("BEGIN:"):
            depth += 1
        elif line.upper().startswith("END:"):
            depth = max(0, depth - 1)
        elif depth == 0 and ":" in line:
            left, value = line.split(":", 1)
            name, *parts = left.split(";")
            params = {}
            for part in parts:
                if "=" in part:
                    key, val = part.split("=", 1)
                    params[key.upper()] = val.strip('"')
            current[name.upper()] = (params, value)
    def sort_key(event):
        # ISO strings with different UTC offsets are not chronologically ordered.
        # All-day events use their calendar date at midnight UTC for sorting only.
        instant = datetime.fromisoformat(event["start"])
        if event["allDay"]:
            instant = instant.replace(tzinfo=timezone.utc)
        return instant.astimezone(timezone.utc), event["title"]

    return sorted(events.values(), key=sort_key), list(dict.fromkeys(warnings))


def demo_events():
    today = date.today()
    entries = [
        (-1, "Reading response", "HISTORY 101", True),
        (0, "Problem set 04", "ECON 101", False),
        (1, "Weekly discussion", "ENVIRON 218", True),
        (2, "Practice quiz", "EECS 183", False),
        (4, "Research outline", "HISTORY 101", True),
        (5, "Market analysis", "ECON 101", False),
        (8, "Programming assignment", "EECS 183", False),
        (12, "Reflection journal", "ENVIRON 218", True),
    ]
    return [
        dict(id=f"demo-{i}", title=title, course=course,
             start=(today + timedelta(days=days)).isoformat() + ("" if all_day else "T23:59:00"),
             allDay=all_day, url="")
        for i, (days, title, course, all_day) in enumerate(entries)
    ]
