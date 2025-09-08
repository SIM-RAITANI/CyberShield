# telegram_group_scraper.py
# pip install telethon==1.36.0

import os
import json
import asyncio
from dotenv import load_dotenv
from telethon import TelegramClient
from telethon.tl.functions.channels import JoinChannelRequest
from telethon.tl.functions.messages import ImportChatInviteRequest

# --- CONFIG ---
# Load environment variables from .env if present
load_dotenv()

_API_ID_STR = os.getenv("TG_API_ID")
print(f"_API_ID_STR: {_API_ID_STR}")
_API_HASH = os.getenv("TG_API_HASH")
print(f"_API_HASH: {_API_HASH}")
if not _API_ID_STR or not _API_HASH:
    raise RuntimeError("TG_API_ID/TG_API_HASH not set. Add them to a .env file or environment.")

API_ID = int(_API_ID_STR)                    # from https://my.telegram.org
API_HASH = _API_HASH                         # from https://my.telegram.org
SESSION_NAME = "user_session"              # will create a .session file
SAVE_DIR = "tg_scrape"

os.makedirs(SAVE_DIR, exist_ok=True)


async def scrape_group(client, group_username: str, limit: int = 0):
    """Scrape all messages + media from a Telegram group/channel, including user metadata."""
    entity = await client.get_entity(group_username)

    log_file = os.path.join(SAVE_DIR, f"{str(group_username).replace('@','')}_messages.jsonl")
    with open(log_file, "a", encoding="utf-8") as f:

        async for msg in client.iter_messages(entity, limit=limit):
            entry = {
                "id": msg.id,
                "date": msg.date.isoformat() if msg.date else None,
                "text": msg.text,
            }

            # --- Fetch sender metadata ---
            if msg.sender_id:
                try:
                    sender = await client.get_entity(msg.sender_id)
                    entry["sender"] = {
                        "user_id": sender.id,
                        "username": getattr(sender, "username", None),
                        "first_name": getattr(sender, "first_name", None),
                        "last_name": getattr(sender, "last_name", None),
                        "phone": getattr(sender, "phone", None),
                    }
                except Exception as e:
                    entry["sender_error"] = str(e)
            else:
                # Handle channel/system/anonymous messages
                if msg.peer_id and hasattr(msg.peer_id, "channel_id"):
                    try:
                        channel = await client.get_entity(msg.peer_id.channel_id)
                        entry["sender"] = {
                            "channel_id": channel.id,
                            "channel_title": getattr(channel, "title", None),
                            "channel_username": getattr(channel, "username", None),
                            "type": "channel_post"
                        }
                    except Exception as e:
                        entry["sender_error"] = f"Channel lookup failed: {e}"
                else:
                    entry["sender"] = {"info": "No sender info (anonymous or system message)"}

            # --- Download media if present ---
            if msg.media:
                try:
                    path = await msg.download_media(file=SAVE_DIR)
                    entry["media_path"] = path
                    print(f"📥 Downloaded media to {path}")
                except Exception as e:
                    entry["media_error"] = str(e)

            f.write(json.dumps(entry, ensure_ascii=False) + "\n")

    print(f"✅ Finished scraping. Messages saved to {log_file}")


async def main():
    async with TelegramClient(SESSION_NAME, API_ID, API_HASH) as client:
        member = input("Are you already a member of the group/channel? (y/n): ").strip().lower()

        if member == "y":
            group = input("Enter group/channel username or ID (e.g. @mygroup or -100...): ").strip()
        else:
            group_type = input("Is it public or private? (public/private): ").strip().lower()

            if group_type == "public":
                username = input("Enter the public group/channel username (e.g. python): ").strip().lstrip("@")
                print(f"🔹 Joining public @{username}...")
                await client(JoinChannelRequest(username))
                group = username

            else:  # private
                invite = input("Enter invite link (e.g. https://t.me/joinchat/AAAAAF...): ").strip()
                if "joinchat/" in invite:
                    invite_hash = invite.split("joinchat/")[-1]
                elif "+" in invite:
                    invite_hash = invite.split("+")[-1]
                else:
                    raise ValueError("Invalid invite link")

                print("🔹 Joining private group/channel...")
                await client(ImportChatInviteRequest(invite_hash))
                group = invite

        limit = input("Limit messages? (0 = all): ").strip()
        limit = int(limit) if limit.isdigit() else 0
        await scrape_group(client, group, limit)


if __name__ == "__main__":
    asyncio.run(main())

