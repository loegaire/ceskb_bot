import pytest

from ctfbot.config import Settings


def test_settings_rejects_client_secret_shaped_discord_token(monkeypatch):
    monkeypatch.setenv("DISCORD_TOKEN", "a" * 32)

    with pytest.raises(RuntimeError, match="Discord bot token"):
        Settings.from_env()
