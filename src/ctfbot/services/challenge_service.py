from __future__ import annotations

from ctfbot.models.challenge import CTFdChallengeDetail
from ctfbot.utils.hash_utils import stable_payload_hash


def challenge_payload_hash(challenge: CTFdChallengeDetail) -> str:
    return stable_payload_hash(
        {
            "id": challenge.challenge_id,
            "name": challenge.name,
            "category": challenge.category,
            "points": challenge.points,
            "solves": challenge.solves,
            "description": challenge.description,
            "connection_info": challenge.connection_info,
            "files": [file.__dict__ for file in challenge.files],
            "solved_by_me": challenge.solved_by_me,
        }
    )
