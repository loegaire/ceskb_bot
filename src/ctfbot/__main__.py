import asyncio

from ctfbot.bot import create_bot
from ctfbot.config import Settings
from ctfbot.db.database import Database
from ctfbot.logging_config import configure_logging


async def amain() -> None:
    settings = Settings.from_env()
    configure_logging(settings.log_level)

    database = Database(settings.database_path)
    await database.connect()

    bot = create_bot(settings, database)
    async with bot:
        await bot.start(settings.discord_token)


def main() -> None:
    asyncio.run(amain())


if __name__ == "__main__":
    main()
