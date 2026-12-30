from datetime import date, timedelta

import pytest

from app.services import feeds
from tests.sample_ics import SAMPLE

URL = "https://example.com/team.ics"


def events(start, end):
    return feeds.expand(feeds.parse(SAMPLE), 7, "#123456", start, end)


def titles(found):
    return sorted(e["title"] for e in found)


def test_repeating_events_are_expanded_and_exclusions_respected():
    assert titles(events(date(2026, 11, 1), date(2026, 12, 1))).count("Band") == 3  # four weekly, minus Nov 12


def test_only_events_in_the_window_come_back():
    assert "Soccer practice" not in titles(events(date(2026, 11, 20), date(2026, 11, 25)))


def test_cancelled_events_are_skipped():
    assert events(date(2026, 11, 13), date(2026, 11, 16)) == []


def test_timed_and_all_day_events_keep_their_details():
    found = {e["title"]: e for e in events(date(2026, 11, 12), date(2026, 11, 27))}
    soccer, holiday = found["Soccer practice"], found["Thanksgiving"]
    assert soccer["start"].startswith("2026-11-12T23:00") and soccer["all_day"] is False
    assert (soccer["location"], soccer["calendar_id"], soccer["color"]) == ("Field 2", 7, "#123456")
    assert (holiday["start"], holiday["end"], holiday["all_day"]) == ("2026-11-26", "2026-11-27", True)


def test_something_that_isnt_a_calendar_is_rejected():
    with pytest.raises(feeds.FeedError):
        feeds.parse("<html>please sign in</html>")


def test_addresses_inside_the_network_are_refused(monkeypatch):
    monkeypatch.setattr(feeds.socket, "getaddrinfo", lambda host, port, **kw: [(None, None, None, "", ("192.168.1.10", port))])
    with pytest.raises(feeds.FeedError):
        feeds.check_host("https://printer.example.com/cal.ics")
    with pytest.raises(feeds.FeedError):
        feeds.check_host("http://calendar.google.com/cal.ics")  # https only


def test_public_addresses_are_allowed(monkeypatch):
    monkeypatch.setattr(feeds.socket, "getaddrinfo", lambda host, port, **kw: [(None, None, None, "", ("142.250.80.46", port))])
    feeds.check_host("https://calendar.google.com/cal.ics")


def test_a_feed_is_downloaded_at_most_once_per_cache_period(monkeypatch):
    feeds._cache.clear()
    calls = []
    monkeypatch.setattr(feeds, "download", lambda url: calls.append(url) or SAMPLE)
    feeds.get_calendar(URL)
    feeds.get_calendar(URL)
    assert len(calls) == 1


def test_the_last_good_copy_is_used_when_a_refresh_fails(monkeypatch):
    feeds._cache.clear()
    monkeypatch.setattr(feeds, "download", lambda url: SAMPLE)
    first = feeds.get_calendar(URL)

    fetched, parsed = feeds._cache[URL]
    feeds._cache[URL] = (fetched - timedelta(hours=1), parsed)  # make it stale

    def failing(url):
        raise feeds.FeedError("Couldn't reach that address.")

    monkeypatch.setattr(feeds, "download", failing)
    assert feeds.get_calendar(URL) is first
