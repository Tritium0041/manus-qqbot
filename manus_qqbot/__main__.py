"""Main entrypoint for the Manus QQBot application."""

import asyncio
from .config import QQBOT_APP_ID, QQBOT_APP_SECRET, MANUS_API_KEY
from .qqbot_client import QQBotClient
from .manus_client import ManusClient
from .session_manager import SessionManager

async def main():
    """Initializes and starts the bot."""
    if not all([QQBOT_APP_ID, QQBOT_APP_SECRET, MANUS_API_KEY]):
        print("Error: Missing required environment variables.")
        print("Please set QQBOT_APP_ID, QQBOT_APP_SECRET, and MANUS_API_KEY.")
        return

    session_manager = SessionManager()
    manus_client = ManusClient(MANUS_API_KEY, session_manager)
    qqbot_client = QQBotClient(manus_client, session_manager)

    print("Starting Manus QQBot...")
    await qqbot_client.start()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("Bot stopped by user.")
