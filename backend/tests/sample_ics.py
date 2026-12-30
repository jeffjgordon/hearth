SAMPLE = "\r\n".join([
    "BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//hearth-test//EN",
    # a timed event (6pm Eastern, written in UTC)
    "BEGIN:VEVENT", "UID:soccer@test", "DTSTART:20261112T230000Z", "DTEND:20261113T000000Z",
    "SUMMARY:Soccer practice", "LOCATION:Field 2", "END:VEVENT",
    # an all-day event
    "BEGIN:VEVENT", "UID:holiday@test", "DTSTART;VALUE=DATE:20261126", "DTEND;VALUE=DATE:20261127",
    "SUMMARY:Thanksgiving", "END:VEVENT",
    # weekly for four weeks, with one week skipped
    "BEGIN:VEVENT", "UID:band@test",
    "DTSTART;TZID=America/New_York:20261105T180000", "DTEND;TZID=America/New_York:20261105T190000",
    "RRULE:FREQ=WEEKLY;COUNT=4", "EXDATE;TZID=America/New_York:20261112T180000",
    "SUMMARY:Band", "END:VEVENT",
    # cancelled
    "BEGIN:VEVENT", "UID:cancelled@test", "DTSTART:20261114T150000Z", "DTEND:20261114T160000Z",
    "STATUS:CANCELLED", "SUMMARY:Cancelled thing", "END:VEVENT",
    "END:VCALENDAR",
]) + "\r\n"
