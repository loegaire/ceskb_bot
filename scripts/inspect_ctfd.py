from __future__ import annotations

import asyncio
import json
import os
import re

import aiohttp
from dotenv import load_dotenv


async def main() -> None:
    load_dotenv()
    token = os.getenv("DEFAULT_CTFD_TOKEN")
    headers = {"Accept": "application/json"}
    if token:
        headers["Authorization"] = f"Token {token}"

    base = "https://ctf.hasblctf.tech"
    paths = [
        "/api/v1/scoreboard/top/50",
        "/api/v1/scoreboard",
        "/api/v1/challenges",
        "/api/v1/submissions",
        "/api/v1/users/me",
        "/api/v1/teams/me",
    ]

    async with aiohttp.ClientSession(headers=headers) as session:
        for path in paths:
            try:
                async with session.get(f"{base}{path}", timeout=20) as response:
                    text = await response.text()
                    content_type = response.headers.get("content-type")
                    print(f"ENDPOINT {path} status={response.status} content_type={content_type}")
                    if "json" in (content_type or ""):
                        data = json.loads(text)
                        redacted = json.dumps(data, indent=2)
                        if token:
                            redacted = redacted.replace(token, "<TOKEN>")
                        print(redacted[:1600])
                    else:
                        print(text[:600])
            except Exception as exc:
                print(f"ENDPOINT {path} error={type(exc).__name__}: {exc}")

        async with session.get(f"{base}/scoreboard", timeout=20) as response:
            text = await response.text()
            print(f"PAGE /scoreboard status={response.status} len={len(text)}")
            patterns = [
                r"/api/v1/scoreboard[^\"']*",
                r"/api/v1/[^\"']*score[^\"']*",
                r"scoreboard",
                r"scores",
            ]
            for pattern in patterns:
                matches = sorted(set(re.findall(pattern, text)))[:10]
                print(f"matches {pattern}: {matches}")
            print(text[:1000])


if __name__ == "__main__":
    asyncio.run(main())
