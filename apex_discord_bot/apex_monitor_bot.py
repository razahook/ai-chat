"""
Apex Legends SteamDB Update Monitor Discord Bot

Monitors https://steamdb.info/app/1172470/history/ for changes and
sends notifications to a Discord channel when updates are detected.
"""

import asyncio
import hashlib
import json
import os
import re
from datetime import datetime
from pathlib import Path
from typing import Optional

import aiohttp
import discord
from discord.ext import commands, tasks
from bs4 import BeautifulSoup

# Configuration
STEAMDB_URL = "https://steamdb.info/app/1172470/history/"
APEX_APP_ID = "1172470"
CHECK_INTERVAL_MINUTES = 5  # How often to check for updates
DATA_FILE = Path(__file__).parent / "apex_last_state.json"

# Discord Bot Setup
intents = discord.Intents.default()
intents.message_content = True
bot = commands.Bot(command_prefix="!", intents=intents)

# Channel ID to send notifications (set via environment variable or command)
NOTIFICATION_CHANNEL_ID: Optional[int] = None


class ApexMonitor:
    """Monitors SteamDB for Apex Legends updates."""

    def __init__(self):
        self.last_state: dict = self._load_state()
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.5",
            "Accept-Encoding": "gzip, deflate, br",
            "Connection": "keep-alive",
            "Upgrade-Insecure-Requests": "1",
            "Sec-Fetch-Dest": "document",
            "Sec-Fetch-Mode": "navigate",
            "Sec-Fetch-Site": "none",
            "Sec-Fetch-User": "?1",
            "Cache-Control": "max-age=0",
        }

    def _load_state(self) -> dict:
        """Load the last known state from file."""
        if DATA_FILE.exists():
            try:
                with open(DATA_FILE, "r") as f:
                    return json.load(f)
            except (json.JSONDecodeError, IOError):
                pass
        return {"last_hash": None, "last_entries": [], "last_check": None}

    def _save_state(self):
        """Save the current state to file."""
        DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
        with open(DATA_FILE, "w") as f:
            json.dump(self.last_state, f, indent=2)

    async def fetch_history(self) -> Optional[str]:
        """Fetch the SteamDB history page."""
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    STEAMDB_URL,
                    headers=self.headers,
                    timeout=aiohttp.ClientTimeout(total=30)
                ) as response:
                    if response.status == 200:
                        return await response.text()
                    else:
                        print(f"[{datetime.now()}] Failed to fetch: HTTP {response.status}")
                        return None
        except Exception as e:
            print(f"[{datetime.now()}] Error fetching SteamDB: {e}")
            return None

    def parse_history(self, html: str) -> list[dict]:
        """Parse the history entries from the HTML."""
        soup = BeautifulSoup(html, "html.parser")
        entries = []

        # Look for the history table
        table = soup.find("table", {"class": "table"})
        if not table:
            # Try alternative selectors
            table = soup.find("div", {"id": "history"})

        if table:
            rows = table.find_all("tr")
            for row in rows:
                cells = row.find_all("td")
                if len(cells) >= 2:
                    entry = {
                        "date": cells[0].get_text(strip=True) if cells else "",
                        "change": cells[1].get_text(strip=True) if len(cells) > 1 else "",
                    }
                    # Look for build ID or other relevant info
                    if len(cells) > 2:
                        entry["details"] = cells[2].get_text(strip=True)

                    # Get the changelist number if available
                    link = row.find("a", href=re.compile(r"/patchnotes/"))
                    if link:
                        entry["patchnotes_link"] = f"https://steamdb.info{link['href']}"

                    entries.append(entry)

        # Alternative: Look for any update-related divs
        if not entries:
            update_divs = soup.find_all("div", {"class": re.compile(r"(history|update|change)")})
            for div in update_divs[:10]:  # Limit to first 10
                text = div.get_text(strip=True)
                if text:
                    entries.append({"change": text[:500]})

        return entries[:20]  # Return max 20 entries

    def compute_hash(self, entries: list[dict]) -> str:
        """Compute a hash of the entries to detect changes."""
        content = json.dumps(entries, sort_keys=True)
        return hashlib.md5(content.encode()).hexdigest()

    async def check_for_updates(self) -> Optional[dict]:
        """Check for new updates. Returns change info if updates found."""
        html = await self.fetch_history()
        if not html:
            return None

        entries = self.parse_history(html)
        if not entries:
            # Page structure might have changed, use raw hash comparison
            current_hash = hashlib.md5(html.encode()).hexdigest()
        else:
            current_hash = self.compute_hash(entries)

        self.last_state["last_check"] = datetime.now().isoformat()

        if self.last_state["last_hash"] is None:
            # First run, just save the state
            self.last_state["last_hash"] = current_hash
            self.last_state["last_entries"] = entries
            self._save_state()
            print(f"[{datetime.now()}] Initial state saved. {len(entries)} entries tracked.")
            return None

        if current_hash != self.last_state["last_hash"]:
            # Changes detected!
            old_entries = self.last_state["last_entries"]

            # Find new entries
            old_changes = {e.get("change", "") for e in old_entries}
            new_entries = [e for e in entries if e.get("change", "") not in old_changes]

            # Update state
            self.last_state["last_hash"] = current_hash
            self.last_state["last_entries"] = entries
            self._save_state()

            return {
                "new_entries": new_entries[:5],  # Limit to 5 newest
                "total_changes": len(entries),
                "timestamp": datetime.now().isoformat()
            }

        self._save_state()
        return None


# Global monitor instance
monitor = ApexMonitor()


def create_update_embed(change_info: dict) -> discord.Embed:
    """Create a Discord embed for update notifications."""
    embed = discord.Embed(
        title="🎮 Apex Legends Update Detected!",
        description="A new update has been detected on SteamDB",
        color=discord.Color.red(),
        timestamp=datetime.now()
    )

    embed.set_thumbnail(url="https://cdn.cloudflare.steamstatic.com/steam/apps/1172470/header.jpg")

    new_entries = change_info.get("new_entries", [])
    if new_entries:
        changes_text = ""
        for entry in new_entries[:5]:
            change = entry.get("change", "Unknown change")[:200]
            date = entry.get("date", "")
            if date:
                changes_text += f"**{date}**: {change}\n"
            else:
                changes_text += f"• {change}\n"

        if changes_text:
            embed.add_field(
                name="📋 Recent Changes",
                value=changes_text[:1024],
                inline=False
            )

    embed.add_field(
        name="🔗 View Full History",
        value=f"[SteamDB History]({STEAMDB_URL})",
        inline=True
    )

    embed.add_field(
        name="📊 Total Entries",
        value=str(change_info.get("total_changes", "N/A")),
        inline=True
    )

    embed.set_footer(text="Apex Legends Update Monitor")

    return embed


@tasks.loop(minutes=CHECK_INTERVAL_MINUTES)
async def check_updates_task():
    """Background task to check for updates periodically."""
    global NOTIFICATION_CHANNEL_ID

    if NOTIFICATION_CHANNEL_ID is None:
        return

    channel = bot.get_channel(NOTIFICATION_CHANNEL_ID)
    if not channel:
        print(f"[{datetime.now()}] Warning: Could not find channel {NOTIFICATION_CHANNEL_ID}")
        return

    print(f"[{datetime.now()}] Checking for Apex Legends updates...")
    change_info = await monitor.check_for_updates()

    if change_info:
        print(f"[{datetime.now()}] Update detected! Sending notification...")
        embed = create_update_embed(change_info)
        await channel.send(embed=embed)


@check_updates_task.before_loop
async def before_check_updates():
    """Wait until the bot is ready before starting the task."""
    await bot.wait_until_ready()


@bot.event
async def on_ready():
    """Called when the bot is ready."""
    print(f"{'='*50}")
    print(f"Apex Legends Update Monitor Bot")
    print(f"{'='*50}")
    print(f"Logged in as: {bot.user.name} ({bot.user.id})")
    print(f"Check interval: Every {CHECK_INTERVAL_MINUTES} minutes")
    print(f"Monitoring: {STEAMDB_URL}")
    print(f"{'='*50}")

    # Start the background task
    if not check_updates_task.is_running():
        check_updates_task.start()


@bot.command(name="setchannel")
@commands.has_permissions(administrator=True)
async def set_channel(ctx):
    """Set the current channel as the notification channel."""
    global NOTIFICATION_CHANNEL_ID
    NOTIFICATION_CHANNEL_ID = ctx.channel.id

    # Save to env file for persistence
    env_path = Path(__file__).parent / ".env"
    with open(env_path, "a") as f:
        f.write(f"\nNOTIFICATION_CHANNEL_ID={ctx.channel.id}")

    await ctx.send(f"✅ This channel will now receive Apex Legends update notifications!")


@bot.command(name="apexcheck")
async def apex_check(ctx):
    """Manually check for Apex Legends updates."""
    await ctx.send("🔍 Checking for Apex Legends updates...")

    change_info = await monitor.check_for_updates()

    if change_info:
        embed = create_update_embed(change_info)
        await ctx.send(embed=embed)
    else:
        embed = discord.Embed(
            title="Apex Legends Status",
            description="No new updates detected since last check.",
            color=discord.Color.green()
        )
        embed.add_field(
            name="Last Check",
            value=monitor.last_state.get("last_check", "Never"),
            inline=True
        )
        embed.add_field(
            name="🔗 View History",
            value=f"[SteamDB]({STEAMDB_URL})",
            inline=True
        )
        await ctx.send(embed=embed)


@bot.command(name="apexstatus")
async def apex_status(ctx):
    """Show the current monitoring status."""
    embed = discord.Embed(
        title="📊 Apex Monitor Status",
        color=discord.Color.blue()
    )

    embed.add_field(
        name="Monitoring URL",
        value=f"[SteamDB History]({STEAMDB_URL})",
        inline=False
    )

    embed.add_field(
        name="Check Interval",
        value=f"Every {CHECK_INTERVAL_MINUTES} minutes",
        inline=True
    )

    embed.add_field(
        name="Last Check",
        value=monitor.last_state.get("last_check", "Never"),
        inline=True
    )

    embed.add_field(
        name="Entries Tracked",
        value=str(len(monitor.last_state.get("last_entries", []))),
        inline=True
    )

    embed.add_field(
        name="Notification Channel",
        value=f"<#{NOTIFICATION_CHANNEL_ID}>" if NOTIFICATION_CHANNEL_ID else "Not set",
        inline=True
    )

    await ctx.send(embed=embed)


@bot.command(name="apexhelp")
async def apex_help(ctx):
    """Show help for Apex monitor commands."""
    embed = discord.Embed(
        title="🎮 Apex Legends Update Monitor - Help",
        description="Commands for the Apex Legends SteamDB update monitor",
        color=discord.Color.orange()
    )

    commands_list = [
        ("!setchannel", "Set current channel for notifications (Admin only)"),
        ("!apexcheck", "Manually check for updates now"),
        ("!apexstatus", "Show monitoring status"),
        ("!apexhelp", "Show this help message"),
    ]

    for cmd, desc in commands_list:
        embed.add_field(name=cmd, value=desc, inline=False)

    embed.set_footer(text="Bot checks for updates automatically every 5 minutes")
    await ctx.send(embed=embed)


def main():
    """Main entry point."""
    global NOTIFICATION_CHANNEL_ID

    # Load token from environment
    token = os.getenv("DISCORD_BOT_TOKEN")

    if not token:
        # Try loading from .env file
        env_path = Path(__file__).parent / ".env"
        if env_path.exists():
            with open(env_path) as f:
                for line in f:
                    line = line.strip()
                    if line and not line.startswith("#") and "=" in line:
                        key, value = line.split("=", 1)
                        os.environ[key.strip()] = value.strip()
            token = os.getenv("DISCORD_BOT_TOKEN")

    # Load notification channel if saved
    channel_id = os.getenv("NOTIFICATION_CHANNEL_ID")
    if channel_id:
        try:
            NOTIFICATION_CHANNEL_ID = int(channel_id)
        except ValueError:
            pass

    if not token:
        print("ERROR: DISCORD_BOT_TOKEN not found!")
        print("\nSetup instructions:")
        print("1. Create a Discord bot at https://discord.com/developers/applications")
        print("2. Copy the bot token")
        print("3. Create a .env file in this directory with:")
        print("   DISCORD_BOT_TOKEN=your_token_here")
        print("4. Invite the bot to your server with these permissions:")
        print("   - Send Messages")
        print("   - Embed Links")
        print("   - Read Message History")
        print("\nBot invite URL template:")
        print("https://discord.com/oauth2/authorize?client_id=YOUR_CLIENT_ID&permissions=2048&scope=bot")
        return

    print("Starting Apex Legends Update Monitor Bot...")
    bot.run(token)


if __name__ == "__main__":
    main()
