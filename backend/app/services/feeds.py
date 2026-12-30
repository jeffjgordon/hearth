"""Outside calendars (Google, school, sports) read through their secret iCal address."""
import ipaddress
import socket
import threading
from datetime import date, datetime, time, timedelta, timezone
from urllib.parse import urljoin, urlsplit

import httpx
import recurring_ical_events
from icalendar import Calendar

from app.services.chores import TZ

CACHE_FOR = timedelta(minutes=10)
MAX_BYTES = 5_000_000
MAX_REDIRECTS = 3

_cache: dict[str, tuple[datetime, Calendar]] = {}
_lock = threading.Lock()


class FeedError(Exception):
    """A problem with a feed, worded for the person who has to fix it."""


def check_host(url: str) -> None:
    """Public https addresses only: a feed must never point at something inside the home network."""
    parts = urlsplit(url)
    if parts.scheme != "https" or not parts.hostname:
        raise FeedError("Calendar addresses must start with https://")
    try:
        found = socket.getaddrinfo(parts.hostname, parts.port or 443, type=socket.SOCK_STREAM)
    except socket.gaierror:
        raise FeedError("That address can't be found.") from None
    if any(not ipaddress.ip_address(info[4][0]).is_global for info in found):
        raise FeedError("That address points inside your network, so it isn't allowed.")


def download(url: str) -> str:
    with httpx.Client(timeout=10, follow_redirects=False, headers={"User-Agent": "Hearth/1.0"}) as client:
        for _ in range(MAX_REDIRECTS + 1):
            check_host(url)  # again after every redirect
            try:
                with client.stream("GET", url) as response:
                    if response.is_redirect:
                        url = urljoin(url, response.headers.get("location", ""))
                        continue
                    if response.status_code in (401, 403, 404, 410):
                        raise FeedError("The calendar service refused that address. If you reset it, paste the new one.")
                    response.raise_for_status()
                    body = bytearray()
                    for chunk in response.iter_bytes():
                        body += chunk
                        if len(body) > MAX_BYTES:
                            raise FeedError("That calendar is too large to load.")
                    return body.decode("utf-8", errors="replace")
            except httpx.HTTPError:
                raise FeedError("Couldn't reach that address.") from None
    raise FeedError("That address redirected too many times.")


def parse(text: str) -> Calendar:
    try:
        return Calendar.from_ical(text)
    except Exception:
        raise FeedError("That address didn't return a calendar.") from None


def get_calendar(url: str) -> Calendar:
    """The parsed feed, downloaded at most every ten minutes. If a refresh fails, the last good copy is used."""
    now = datetime.now(timezone.utc)
    with _lock:
        cached = _cache.get(url)
    if cached and now - cached[0] < CACHE_FOR:
        return cached[1]
    try:
        parsed = parse(download(url))
    except FeedError:
        if cached:
            return cached[1]
        raise
    with _lock:
        _cache[url] = (now, parsed)
    return parsed


def _iso(value) -> str:
    if isinstance(value, datetime) and value.tzinfo is None:
        value = value.replace(tzinfo=TZ)  # a time with no time zone: assume the family's
    return value.isoformat()


def expand(calendar: Calendar, calendar_id: int, color: str, start: date, end: date) -> list[dict]:
    """The feed's events between two dates (end excluded), repeating events included."""
    window_start = datetime.combine(start, time.min, tzinfo=TZ)
    window_end = datetime.combine(end, time.min, tzinfo=TZ)
    found = []
    for event in recurring_ical_events.of(calendar).between(window_start, window_end):
        if "DTSTART" not in event or str(event.get("STATUS", "")).upper() == "CANCELLED":
            continue
        first = event.decoded("DTSTART")
        last = event.decoded("DTEND") if "DTEND" in event else None
        found.append({
            "id": f"feed-{calendar_id}-{event.get('UID', '')}-{_iso(first)}",
            "calendar_id": calendar_id,
            "title": str(event.get("SUMMARY", "")).strip() or "(no title)",
            "start": _iso(first),
            "end": _iso(last) if last is not None else None,
            "all_day": not isinstance(first, datetime),
            "location": str(event.get("LOCATION", "")).strip() or None,
            "description": str(event.get("DESCRIPTION", "")).strip()[:500] or None,
            "color": color,
        })
    return found