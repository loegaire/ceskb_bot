from ctfbot.models.event import CTFtimeEvent
from ctfbot.utils.time_utils import event_status, parse_ctftime_timestamp


def test_event_status_uses_start_and_finish_boundaries():
    event = CTFtimeEvent(
        event_id=1,
        title="Demo",
        url=None,
        description=None,
        start_ts=100,
        finish_ts=200,
        format=None,
        weight=None,
    )

    assert event_status(event, now_ts=99) == "upcoming"
    assert event_status(event, now_ts=100) == "live"
    assert event_status(event, now_ts=199) == "live"
    assert event_status(event, now_ts=200) == "ended"


def test_parse_ctftime_timestamp_accepts_zulu_iso8601():
    assert parse_ctftime_timestamp("2026-05-31T12:34:56Z") == 1780230896


def test_parse_ctftime_timestamp_accepts_offset_iso8601():
    assert parse_ctftime_timestamp("2026-05-31T08:34:56-04:00") == 1780230896
