# Apex Legends SteamDB Update Monitor Discord Bot

A Discord bot that monitors [SteamDB](https://steamdb.info/app/1172470/history/) for Apex Legends updates and sends notifications to your Discord server.

## Features

- Automatic monitoring every 5 minutes
- Discord embed notifications with update details
- Manual check command
- Status command to view monitoring info
- Persistent state tracking (survives restarts)

## Setup

### 1. Create a Discord Bot

1. Go to [Discord Developer Portal](https://discord.com/developers/applications)
2. Click "New Application" and give it a name
3. Go to the "Bot" section
4. Click "Reset Token" and copy the token
5. Enable "Message Content Intent" under Privileged Gateway Intents

### 2. Invite the Bot to Your Server

Use this URL template (replace `YOUR_CLIENT_ID` with your application's client ID from the Developer Portal):

```
https://discord.com/oauth2/authorize?client_id=YOUR_CLIENT_ID&permissions=2048&scope=bot
```

### 3. Configure the Bot

1. Copy `.env.example` to `.env`:
   ```bash
   cp .env.example .env
   ```

2. Edit `.env` and add your bot token:
   ```
   DISCORD_BOT_TOKEN=your_actual_token_here
   ```

### 4. Install Dependencies

```bash
pip install -r requirements.txt
```

### 5. Run the Bot

```bash
python apex_monitor_bot.py
```

## Commands

| Command | Description |
|---------|-------------|
| `!setchannel` | Set current channel for update notifications (Admin only) |
| `!apexcheck` | Manually check for updates now |
| `!apexstatus` | Show current monitoring status |
| `!apexhelp` | Show help message |

## How It Works

1. The bot checks the SteamDB history page every 5 minutes
2. It compares the current page state with the last known state
3. If changes are detected, it sends a notification to the configured channel
4. State is saved to `apex_last_state.json` for persistence

## Configuration

Edit `apex_monitor_bot.py` to customize:

- `CHECK_INTERVAL_MINUTES` - How often to check (default: 5)
- `STEAMDB_URL` - The SteamDB URL to monitor

## Running as a Service (Linux)

Create a systemd service file at `/etc/systemd/system/apex-monitor.service`:

```ini
[Unit]
Description=Apex Legends Update Monitor Discord Bot
After=network.target

[Service]
Type=simple
User=your_user
WorkingDirectory=/path/to/apex_discord_bot
ExecStart=/usr/bin/python3 apex_monitor_bot.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

Then enable and start:

```bash
sudo systemctl enable apex-monitor
sudo systemctl start apex-monitor
```
