
# DABDex

A starter Discord character-collecting bot written in Python using `discord.py` and SQLite.

## Included
- Random character spawns in a configured channel
- `/catch` to claim the current spawn
- `/collection`, `/profile`, and `/dex`
- `/spawnchannel` and `/spawn` for server managers
- SQLite persistence for collections and server spawn-channel settings

## 1. Create the Discord application
1. Open the Discord Developer Portal: https://discord.com/developers/applications
2. Create an application named **DABDex**, then add a Bot.
3. Copy the bot token. Keep it private; never post it in a server or share it with anyone.
4. Under OAuth2 > URL Generator, select `bot` and `applications.commands`.
5. Give it permission to View Channels, Send Messages, Embed Links, and Read Message History.
6. Open the generated invite URL and add the bot to your server.

## 2. Install and run
Python 3.10 or newer is recommended.

```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate

pip install -r requirements.txt
```

Copy `.env.example` to `.env`, then paste your bot token after `DISCORD_TOKEN=`.

Run:

```bash
python bot.py
```

## 3. Configure the server
1. In your server, run `/spawnchannel` and choose the channel for spawns.
2. Use `/spawn` to test a spawn immediately.
3. Players type `/catch` with the exact character name.
4. Use `/collection`, `/profile`, and `/dex`.

Automatic spawns happen every `SPAWN_INTERVAL_MINUTES` minutes (default 30).

## 4. Add your own characters
Edit `data/characters.json`. Each entry needs a unique `id`, a `name`, and a `rarity`. An optional `image` must be a publicly accessible image URL.

Example:

```json
{
  "id": "my_character_01",
  "name": "Pixel Wizard",
  "rarity": "Epic",
  "image": "https://example.com/pixel-wizard.png"
}
```

Supported rarity labels: Common, Uncommon, Rare, Epic, Legendary, Mythic, Secret.

## Notes
- This is a working starter foundation, not a full BallsDex feature clone.
- The first version stores collections separately per Discord server.
- Spawns are held in memory, so a bot restart clears any currently active spawn; collected characters remain saved in SQLite.
- Trading, shiny variants, pagination, cooldowns, and a web-based admin panel are planned extensions.
- If commands do not appear immediately, wait a few minutes and confirm the bot has the `applications.commands` scope.
