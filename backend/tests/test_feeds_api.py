import pytest

from app.services import feeds
from tests.sample_ics import SAMPLE

URL = "https://calendar.google.com/calendar/ical/me%40example.com/private-abc123/basic.ics"
RANGE = {"start": "2026-11-01", "end": "2026-12-01"}


@pytest.fixture(autouse=True)
def fake_download(monkeypatch):
    feeds._cache.clear()
    monkeypatch.setattr(feeds, "download", lambda url: SAMPLE)


def connect(client, name="Google", url=URL, color="#4285f4"):
    return client.post("/calendars/", json={"name": name, "color": color, "feed_url": url})


def feed_events(client):
    return client.get("/calendars/feeds/events", params=RANGE).json()


def test_connecting_a_calendar_never_exposes_its_address(client, family):
    r = connect(client)
    assert r.status_code == 201
    assert (r.json()["kind"], r.json()["name"]) == ("feed", "Google")
    assert "private-abc123" not in r.text
    assert "private-abc123" not in client.get("/calendars/").text


def test_webcal_addresses_are_accepted(client, family, monkeypatch):
    seen = []
    monkeypatch.setattr(feeds, "download", lambda url: seen.append(url) or SAMPLE)
    assert connect(client, url="webcal://example.com/team.ics").status_code == 201
    assert seen == ["https://example.com/team.ics"]


def test_a_bad_address_is_rejected_and_nothing_is_saved(client, family, monkeypatch):
    def broken(url):
        raise feeds.FeedError("Couldn't reach that address.")

    monkeypatch.setattr(feeds, "download", broken)
    r = connect(client)
    assert (r.status_code, r.json()["detail"]) == (422, "Couldn't reach that address.")
    assert [c["kind"] for c in client.get("/calendars/").json()] == ["family"]
    assert connect(client, url="http://example.com/a.ics").status_code == 422  # https only


def test_feed_events_come_back_for_the_dates_on_screen(client, family):
    feed = connect(client).json()
    body = feed_events(client)
    assert body["errors"] == []
    assert sorted(e["title"] for e in body["events"]) == ["Band", "Band", "Band", "Soccer practice", "Thanksgiving"]
    assert {e["calendar_id"] for e in body["events"]} == {feed["id"]}


def test_an_archived_feed_stops_showing(client, family):
    feed = connect(client).json()
    assert client.patch(f"/calendars/{feed['id']}", json={"is_archived": True}).status_code == 200
    assert feed_events(client)["events"] == []


def test_one_broken_feed_does_not_hide_the_others(client, family, monkeypatch):
    good, bad = connect(client, "Good").json(), connect(client, "Bad", url=URL + "-2").json()
    feeds._cache.clear()

    def flaky(url):
        if url == URL:
            return SAMPLE
        raise feeds.FeedError("Couldn't reach that address.")

    monkeypatch.setattr(feeds, "download", flaky)
    body = feed_events(client)
    assert {e["calendar_id"] for e in body["events"]} == {good["id"]}
    assert [(p["calendar_id"], p["message"]) for p in body["errors"]] == [(bad["id"], "Couldn't reach that address.")]


def test_a_reset_address_can_be_replaced(client, family, monkeypatch):
    feed = connect(client).json()
    seen = []
    monkeypatch.setattr(feeds, "download", lambda url: seen.append(url) or SAMPLE)
    r = client.patch(f"/calendars/{feed['id']}", json={"feed_url": "https://example.com/new.ics"})
    assert r.status_code == 200 and seen == ["https://example.com/new.ics"]


def test_events_cannot_be_added_to_a_connected_calendar(client, family):
    feed = connect(client).json()
    body = {"title": "X", "start_time": "2026-11-12T15:00:00", "end_time": "2026-11-12T16:00:00", "calendar_ids": [feed["id"]]}
    assert client.post("/events/", json=body).status_code == 404
