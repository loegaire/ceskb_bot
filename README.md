# CTF Discord Bot

Discord bot that creates and maintains a per-event CTF workspace from CTFtime
metadata and CTFd APIs.

## Features

- `/ctf ctftime_id:<id> [ctfd_url:<url>] [team_name:<name>]`
- `/config ctftime_id:<id> [team_name:<name>] [team_token:<token>] [ctfd_url:<url>]`
- `/upcoming` and `/ongoing` CTFtime event discovery
- One Discord category per CTF event
- Fixed read-only `ℹ-𝗜𝗡𝗙𝗢`, `🏆-𝗦𝗖𝗢𝗥𝗘𝗕𝗢𝗔𝗥𝗗-〔№rank〕`, and
  `📢-𝗡𝗢𝗧𝗜𝗙𝗜𝗖𝗔𝗧𝗜𝗢𝗡𝗦` channels
- One normal text channel per visible CTFd challenge, directly under the event
  category
- Challenge channels use bracketed category labels, such as
  `〔pwn〕-baby-bof` and `〔solved〕-〔rev〕-baby-go`
- Persistent info, timer, top-50 scoreboard, and team-rank messages edited on
  every poll
- Team solves are detected from CTFd challenge state, scoreboard solve data,
  and per-challenge solve lists
- SQLite persistence so restarts and reruns do not duplicate channels/messages
- CTFd token support through environment variables or per-event `/config`

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Edit `.env`:

```env
DISCORD_TOKEN=your_discord_bot_token
DEFAULT_CTFD_TOKEN=your_ctfd_token
DEFAULT_TEAM_NAME=your_exact_team_name
DATABASE_PATH=data/ctfbot.sqlite3
POLL_INTERVAL_SECONDS=10
LOG_LEVEL=INFO
DISCORD_GUILD_ID=your_test_guild_id
```

Run:

```bash
PYTHONPATH=src python -m ctfbot
```

## Discord OAuth2

Scopes:

- `bot`
- `applications.commands`

Required bot permissions:

- Manage Channels
- View Channels
- Send Messages
- Embed Links
- Read Message History

Useful optional permissions:

- Attach Files
- Manage Messages

## Commands

```text
/ctf ctftime_id:<int> ctfd_url:<optional url> team_name:<optional exact name>
/config ctftime_id:<int> team_name:<optional exact name> team_token:<optional token> ctfd_url:<optional url>
/upcoming
/ongoing
/ctf_status
/ctf_remove ctftime_id:<int> delete_channels:<optional bool>
```

`/ctf` creates or updates the event category, fixed channels, persistent info
messages, scoreboard messages, notifications, and challenge channels.

`/config` updates per-event tracking settings. The bot response only says that
`<user> used /config` and that secrets are hidden; it never echoes the token.
The token is stored in the local SQLite database, so protect `data/ctfbot.sqlite3`
like any other secret-bearing file. Prefer `.env` for long-lived tokens when
possible.

`/upcoming` shows up to 10 upcoming CTFtime events with ID, title, start/end,
format, weight, URL, and CTFtime link.

`/ongoing` shows currently live CTFtime events with the same details.

`delete_channels` defaults to false. The remove command disables polling and
only deletes channels when explicitly requested.

## Channel Behavior

The bot maintains these fixed channels:

- `ℹ-𝗜𝗡𝗙𝗢`: event details, timer, and solve congratulations
- `🏆-𝗦𝗖𝗢𝗥𝗘𝗕𝗢𝗔𝗥𝗗-〔№rank〕`: top 50 and tracked-team rank
- `📢-𝗡𝗢𝗧𝗜𝗙𝗜𝗖𝗔𝗧𝗜𝗢𝗡𝗦`: new CTFd notifications

The fixed channels are read-only for `@everyone`; the bot keeps permission to
send and edit messages.

Challenge channels are normal text channels directly under the event category.
Examples:

```text
〔pwn〕-baby-bof
〔web〕-login-2
〔for〕-quick-response
〔solved〕-〔rev〕-baby-go
```

Challenge file resources are linked to the author-provided CTFd URLs. The bot
does not download and reupload handouts.
