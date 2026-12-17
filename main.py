from dotenv import load_dotenv

load_dotenv()

from src import bot  # noqa: E402  (env must load before the client is built)

if __name__ == "__main__":
    bot.run_discord_bot()
