from ctfbot.services.ctftime_client import normalize_ctftime_events


def test_normalize_ctftime_events_accepts_list_payload():
    events = normalize_ctftime_events(
        [
            {
                "id": 3301,
                "title": "HASBLCTF26",
                "url": "https://www.hasblctf.tech/",
                "start": "2026-05-29T13:00:00Z",
                "finish": "2026-05-31T13:00:00Z",
                "format": "Jeopardy",
                "weight": 0,
            }
        ]
    )

    assert len(events) == 1
    assert events[0].event_id == 3301
    assert events[0].title == "HASBLCTF26"


def test_normalize_ctftime_events_accepts_data_payload():
    events = normalize_ctftime_events(
        {
            "data": [
                {
                    "id": 1,
                    "title": "Demo",
                    "start": "2026-06-01T00:00:00Z",
                    "finish": "2026-06-02T00:00:00Z",
                }
            ]
        }
    )

    assert events[0].event_id == 1
