from ctfbot.services.ctfd_client import (
    normalize_scoreboard_payload,
    normalize_challenge_detail,
    normalize_challenge_summary,
    normalize_scoreboard_entry,
)


def test_normalize_challenge_summary_accepts_ctfd_shape():
    challenge = normalize_challenge_summary(
        {
            "id": 42,
            "name": "baby bof",
            "category": "pwn",
            "value": 500,
            "solves": 12,
            "solved_by_me": False,
        }
    )

    assert challenge.challenge_id == "42"
    assert challenge.name == "baby bof"
    assert challenge.category == "pwn"
    assert challenge.points == 500
    assert challenge.solves == 12
    assert challenge.solved_by_me is False


def test_normalize_challenge_detail_extracts_connection_info_and_files():
    challenge = normalize_challenge_detail(
        {
            "id": 42,
            "name": "baby bof",
            "category": "pwn",
            "value": 500,
            "solves": 12,
            "description": "Run `nc host 31337`",
            "connection_info": "nc host 31337",
            "files": ["https://ctfd.example/files/dist.zip"],
            "solved_by_me": True,
        }
    )

    assert challenge.connection_info == "nc host 31337"
    assert challenge.files[0].url == "https://ctfd.example/files/dist.zip"
    assert challenge.solved_by_me is True


def test_normalize_scoreboard_entry_accepts_account_payload():
    entry = normalize_scoreboard_entry(
        {
            "pos": 3,
            "account_id": 99,
            "account_url": "/teams/99",
            "account": "ourTeam",
            "score": 11000,
        }
    )

    assert entry.rank == 3
    assert entry.name == "ourTeam"
    assert entry.score == 11000
    assert entry.account_id == "99"


def test_normalize_scoreboard_payload_accepts_rank_keyed_top_payload():
    entries = normalize_scoreboard_payload(
        {
            "success": True,
            "data": {
                "1": {
                    "id": 48,
                    "account_url": "/teams/48",
                    "name": "mimi",
                    "score": 8260,
                    "solves": [
                        {
                            "challenge_id": 17,
                            "user_id": 65,
                            "value": 475,
                            "date": "2026-05-29T17:50:06.910331Z",
                        }
                    ],
                },
                "2": {
                    "id": 32,
                    "account_url": "/teams/32",
                    "name": "Phantom Blaze",
                    "score": 8000,
                    "solves": [],
                },
            },
        }
    )

    assert entries[0].rank == 1
    assert entries[0].name == "mimi"
    assert entries[0].account_id == "48"
    assert entries[0].solves[0].challenge_id == "17"
    assert entries[0].solves[0].user_id == "65"
    assert entries[1].rank == 2
