import unittest
from campussync.calendar import parse_calendar, demo_events


def calendar(*lines):
    return "\r\n".join(("BEGIN:VCALENDAR", "VERSION:2.0", *lines, "END:VCALENDAR"))


class CalendarTests(unittest.TestCase):
    def test_canvas_event(self):
        data = calendar("BEGIN:VEVENT", "UID:123", "SUMMARY:Problem set [ECON 101]",
                        "DTSTART;TZID=America/Detroit:20270115T235900",
                        "URL:https://example.com/assignment", "END:VEVENT")
        events, warnings = parse_calendar(data)
        self.assertEqual(warnings, [])
        self.assertEqual(events[0]["course"], "ECON 101")
        self.assertEqual(events[0]["title"], "Problem set")
        self.assertEqual(events[0]["start"], "2027-01-15T23:59:00-05:00")
        self.assertFalse(events[0]["allDay"])

    def test_folded_escaped_all_day(self):
        data = calendar("BEGIN:VEVENT", "UID:1", "SUMMARY:Read chapter\\, ",
                        " then write [History]", "DTSTART;VALUE=DATE:20270110", "END:VEVENT")
        events, _ = parse_calendar(data)
        self.assertEqual(events[0]["title"], "Read chapter, then write")
        self.assertEqual(events[0]["start"], "2027-01-10")
        self.assertTrue(events[0]["allDay"])

    def test_invalid_and_cancelled(self):
        data = calendar("BEGIN:VEVENT", "DTSTART:bogus", "END:VEVENT",
                        "BEGIN:VEVENT", "STATUS:CANCELLED", "DTSTART:20270110T120000Z", "END:VEVENT")
        events, warnings = parse_calendar(data)
        self.assertEqual(events, [])
        self.assertEqual(len(warnings), 1)

    def test_recurrences_and_deduplication(self):
        event = ["BEGIN:VEVENT", "UID:1", "DTSTART:20270110T120000Z",
                 "RRULE:FREQ=WEEKLY", "URL:javascript:alert(1)", "END:VEVENT"]
        events, warnings = parse_calendar(calendar(*event, *event))
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0]["url"], "")
        self.assertEqual(len(warnings), 1)

    def test_nested_alarm_ignored(self):
        data = calendar("BEGIN:VEVENT", "UID:1", "SUMMARY:Exam",
                        "DTSTART:20270110T120000Z", "BEGIN:VALARM", "SUMMARY:Reminder",
                        "END:VALARM", "END:VEVENT")
        self.assertEqual(parse_calendar(data)[0][0]["title"], "Exam")

    def test_floating_timezone(self):
        data = calendar("BEGIN:VEVENT", "DTSTART:20270701T120000", "END:VEVENT")
        self.assertEqual(parse_calendar(data, "America/Detroit")[0][0]["start"],
                         "2027-07-01T12:00:00-04:00")

    def test_mixed_timezones_sort_by_instant(self):
        data = calendar(
            "BEGIN:VEVENT", "UID:1", "SUMMARY:Detroit",
            "DTSTART;TZID=America/Detroit:20270115T090000", "END:VEVENT",
            "BEGIN:VEVENT", "UID:2", "SUMMARY:UTC",
            "DTSTART:20270115T130000Z", "END:VEVENT",
            "BEGIN:VEVENT", "UID:3", "SUMMARY:All day",
            "DTSTART;VALUE=DATE:20270115", "END:VEVENT")
        events, warnings = parse_calendar(data)
        self.assertEqual(warnings, [])
        self.assertEqual([event["title"] for event in events],
                         ["All day", "UTC", "Detroit"])

    def test_reject_noncanonical_datetime(self):
        data = calendar("BEGIN:VEVENT", "DTSTART:20270115T93000Z",
                        "END:VEVENT")
        events, warnings = parse_calendar(data)
        self.assertEqual(events, [])
        self.assertEqual(len(warnings), 1)

    def test_invalid_calendar(self):
        with self.assertRaises(ValueError):
            parse_calendar("not ICS")

    def test_demo(self):
        self.assertEqual(len(demo_events()), 8)


if __name__ == "__main__":
    unittest.main()
