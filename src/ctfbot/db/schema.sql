CREATE TABLE IF NOT EXISTS tracked_events (
    guild_id TEXT NOT NULL,
    ctftime_id INTEGER NOT NULL,

    title TEXT NOT NULL,
    ctfd_url TEXT NOT NULL,
    team_name TEXT,
    ctfd_token TEXT,

    start_ts INTEGER,
    finish_ts INTEGER,
    description TEXT,
    format TEXT,
    weight REAL,
    ctftime_url TEXT,

    discord_category_id TEXT,
    info_channel_id TEXT,
    scoreboard_channel_id TEXT,
    notifications_channel_id TEXT,

    info_message_id TEXT,
    timer_message_id TEXT,
    scoreboard_top_message_id TEXT,
    scoreboard_team_message_id TEXT,

    last_notification_id INTEGER DEFAULT 0,
    last_ctftime_fetch_ts INTEGER DEFAULT 0,
    last_ctfd_fetch_ts INTEGER DEFAULT 0,
    last_scoreboard_fetch_ts INTEGER DEFAULT 0,
    last_sync_ts INTEGER DEFAULT 0,

    last_error TEXT,
    enabled INTEGER NOT NULL DEFAULT 1,

    PRIMARY KEY (guild_id, ctftime_id)
);

CREATE TABLE IF NOT EXISTS challenge_channels (
    guild_id TEXT NOT NULL,
    ctftime_id INTEGER NOT NULL,
    challenge_id TEXT NOT NULL,

    challenge_name TEXT NOT NULL,
    category_name TEXT NOT NULL,
    channel_name TEXT NOT NULL,

    discord_channel_id TEXT,
    first_message_id TEXT,

    points INTEGER,
    solves INTEGER,

    solved_by_me INTEGER NOT NULL DEFAULT 0,
    last_payload_hash TEXT,
    last_seen_ts INTEGER,

    PRIMARY KEY (guild_id, ctftime_id, challenge_id)
);

CREATE TABLE IF NOT EXISTS seen_notifications (
    guild_id TEXT NOT NULL,
    ctftime_id INTEGER NOT NULL,
    notification_id TEXT NOT NULL,
    posted_message_id TEXT,
    created_ts INTEGER,

    PRIMARY KEY (guild_id, ctftime_id, notification_id)
);

CREATE TABLE IF NOT EXISTS scoreboard_snapshots (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    guild_id TEXT NOT NULL,
    ctftime_id INTEGER NOT NULL,
    captured_ts INTEGER NOT NULL,
    payload_json TEXT NOT NULL
);
